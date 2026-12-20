"""Authentication and organization/branch/catalog REST API."""
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.business_logic.security import authenticate, create_session, enforce_rate_limit, hash_password, token_digest, verify_password
from app.data_access.database import get_session
from app.data_access.models import AuthSession, Branch, BranchMembership, CafeTable, MenuItem, Organization, RealtimeOutbox, User
from app.presentation.schemas import BranchIn, BranchOut, LoginIn, MembershipIn, MembershipOut, MenuIn, MenuOut, MenuPatch, OrgIn, OrganizationOut, ProfilePatch, RegisterIn, TableIn, TableOut, TablePatch, TokenOut, UserOut

router = APIRouter(prefix="/api/v1", tags=["authentication", "master data"])


def current_user(authorization: str | None = Header(default=None), db: Session = Depends(get_session)) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Bearer token required", headers={"WWW-Authenticate": "Bearer"})
    token = authorization[7:].strip()
    if not token:
        raise HTTPException(401, "Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})
    user = authenticate(db, token)
    if user is None:
        raise HTTPException(401, "Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})
    return user


def require_branch(db: Session, user: User, branch_id: UUID, roles: set[str]) -> Branch:
    branch = db.get(Branch, branch_id)
    if branch is None:
        raise HTTPException(404, "Branch not found")
    if not branch.is_active:
        raise HTTPException(404, "Branch not found")
    if branch.organization.owner_id == user.id:
        return branch
    membership = db.scalar(select(BranchMembership).where(BranchMembership.user_id == user.id, BranchMembership.branch_id == branch_id))
    if membership is None:
        raise HTTPException(403, "Branch access denied")
    if membership.role not in roles:
        raise HTTPException(403, "Insufficient branch role")
    return branch


def require_owner(db: Session, user: User, organization_id: UUID) -> Organization:
    org = db.get(Organization, organization_id)
    if org is None or not org.is_active:
        raise HTTPException(404, "Organization not found")
    if org.owner_id != user.id:
        raise HTTPException(403, "Organization access denied")
    return org


@router.post("/auth/register", status_code=201, response_model=TokenOut)
def register(payload: RegisterIn, request: Request, db: Session = Depends(get_session)):
    if not enforce_rate_limit(f"register:{request.client.host if request.client else 'unknown'}", limit=20):
        raise HTTPException(429, "Too many registration attempts")
    email = str(payload.email).strip().lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(409, "Email is already registered")
    user = User(name=payload.name, email=email, password_hash=hash_password(payload.password))
    db.add(user)
    try:
        db.flush()
        token, session = create_session(db, user)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email is already registered") from None
    return {"access_token": token, "token_type": "bearer", "expires_at": session.expires_at, "user": user}


@router.post("/auth/login", response_model=TokenOut)
def login(payload: LoginIn, request: Request, db: Session = Depends(get_session)):
    if not enforce_rate_limit(f"login:{request.client.host if request.client else 'unknown'}", limit=10):
        raise HTTPException(429, "Too many login attempts")
    user = db.scalar(select(User).where(User.email == str(payload.email).lower()))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Email or password is incorrect", headers={"WWW-Authenticate": "Bearer"})
    token, session = create_session(db, user)
    db.commit()
    return {"access_token": token, "token_type": "bearer", "expires_at": session.expires_at, "user": user}


@router.post("/auth/logout", status_code=204)
def logout(authorization: str | None = Header(default=None), db: Session = Depends(get_session)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Bearer token required")
    digest = token_digest(authorization[7:].strip())
    session = db.scalar(select(AuthSession).where(AuthSession.token_digest == digest, AuthSession.revoked_at.is_(None), AuthSession.expires_at > datetime.now(timezone.utc)))
    if session is None:
        raise HTTPException(401, "Invalid or expired token")
    session.revoked_at = datetime.now(timezone.utc)
    db.commit()
    return Response(status_code=204)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user


@router.get("/me/permissions")
def my_permissions(user: User = Depends(current_user), db: Session = Depends(get_session)):
    """Return only the caller's own operational scopes for role-aware navigation."""
    memberships = db.execute(
        select(BranchMembership.branch_id, BranchMembership.role)
        .join(Branch, Branch.id == BranchMembership.branch_id)
        .where(BranchMembership.user_id == user.id, Branch.is_active.is_(True))
    ).all()
    owned_branches = db.execute(
        select(Branch.id)
        .join(Organization, Organization.id == Branch.organization_id)
        .where(Organization.owner_id == user.id, Organization.is_active.is_(True), Branch.is_active.is_(True))
    ).all()
    owned_organizations = db.scalars(
        select(Organization.id).where(Organization.owner_id == user.id, Organization.is_active.is_(True))
    ).all()
    return {
        "branch_roles": {str(branch_id): role for branch_id, role in memberships if role in {"STAFF", "BRANCH_ADMIN"}},
        "owned_branches": [str(branch_id) for (branch_id,) in owned_branches],
        "owned_organizations": [str(organization_id) for organization_id in owned_organizations],
    }


@router.patch("/me", response_model=UserOut)
def update_me(payload: ProfilePatch, user: User = Depends(current_user), db: Session = Depends(get_session)):
    user.name = payload.name.strip()
    if not user.name:
        raise HTTPException(422, "Name must not be blank")
    db.commit()
    db.refresh(user)
    return user


@router.get("/organizations", response_model=list[OrganizationOut])
def list_organizations(db: Session = Depends(get_session)):
    return list(db.scalars(select(Organization).where(Organization.is_active.is_(True)).order_by(Organization.name)))


@router.post("/organizations", status_code=201, response_model=OrganizationOut)
def create_organization(payload: OrgIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    # Organization creation is an owner-only action. Public registration never grants
    # OWNER; the first owner must be provisioned through the trusted setup process.
    if db.scalar(select(Organization.id).where(Organization.owner_id == user.id)) is None:
        raise HTTPException(403, "An existing organization owner is required")
    org = Organization(name=payload.name.strip(), owner_id=user.id)
    db.add(org); db.commit(); db.refresh(org)
    return org


@router.get("/organizations/{organization_id}", response_model=OrganizationOut)
def get_organization(organization_id: UUID, db: Session = Depends(get_session)):
    org = db.get(Organization, organization_id)
    if org is None or not org.is_active: raise HTTPException(404, "Organization not found")
    return org


@router.patch("/organizations/{organization_id}", response_model=OrganizationOut)
def update_organization(organization_id: UUID, payload: OrgIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    org = require_owner(db, user, organization_id); org.name = payload.name.strip(); db.commit(); db.refresh(org); return org


@router.delete("/organizations/{organization_id}", status_code=204)
def deactivate_organization(organization_id: UUID, user: User = Depends(current_user), db: Session = Depends(get_session)):
    org = require_owner(db, user, organization_id); org.is_active = False
    db.execute(Branch.__table__.update().where(Branch.organization_id == org.id).values(is_active=False))
    db.commit(); return Response(status_code=204)


@router.get("/branches", response_model=list[BranchOut])
def list_branches(organization_id: UUID | None = Query(default=None), db: Session = Depends(get_session)):
    stmt = select(Branch).join(Organization).where(Branch.is_active.is_(True), Organization.is_active.is_(True))
    if organization_id: stmt = stmt.where(Branch.organization_id == organization_id)
    return list(db.scalars(stmt.order_by(Branch.name)))


@router.post("/branches", status_code=201, response_model=BranchOut)
def create_branch(organization_id: UUID, payload: BranchIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    org = require_owner(db, user, organization_id)
    branch = Branch(organization_id=org.id, name=payload.name.strip(), address=payload.address.strip(), timezone=payload.timezone)
    db.add(branch); db.commit(); db.refresh(branch); return branch


@router.get("/branches/{branch_id}", response_model=BranchOut)
def get_branch(branch_id: UUID, db: Session = Depends(get_session)):
    branch = db.get(Branch, branch_id)
    if branch is None or not branch.is_active or not branch.organization.is_active: raise HTTPException(404, "Branch not found")
    return branch


@router.put("/branches/{branch_id}", response_model=BranchOut)
def update_branch(branch_id: UUID, payload: BranchIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    branch = db.get(Branch, branch_id)
    if branch is None: raise HTTPException(404, "Branch not found")
    require_owner(db, user, branch.organization_id)
    branch.name, branch.address, branch.timezone = payload.name.strip(), payload.address.strip(), payload.timezone
    db.commit(); db.refresh(branch); return branch


@router.delete("/branches/{branch_id}", status_code=204)
def deactivate_branch(branch_id: UUID, user: User = Depends(current_user), db: Session = Depends(get_session)):
    branch = db.get(Branch, branch_id)
    if branch is None: raise HTTPException(404, "Branch not found")
    require_owner(db, user, branch.organization_id); branch.is_active = False; db.commit(); return Response(status_code=204)


@router.get("/branches/{branch_id}/memberships", response_model=list[MembershipOut])
def list_memberships(branch_id: UUID, user: User = Depends(current_user), db: Session = Depends(get_session)):
    require_branch(db, user, branch_id, {"BRANCH_ADMIN"})
    return list(db.scalars(select(BranchMembership).options(joinedload(BranchMembership.user)).where(BranchMembership.branch_id == branch_id).order_by(BranchMembership.created_at)))


@router.put("/branches/{branch_id}/memberships", status_code=201, response_model=MembershipOut)
def assign_membership(branch_id: UUID, payload: MembershipIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    branch = db.get(Branch, branch_id)
    if branch is None: raise HTTPException(404, "Branch not found")
    require_owner(db, user, branch.organization_id)
    if payload.role not in {"STAFF", "BRANCH_ADMIN"}: raise HTTPException(422, "Role must be STAFF or BRANCH_ADMIN")
    if db.get(User, payload.user_id) is None: raise HTTPException(404, "User not found")
    member = db.scalar(select(BranchMembership).where(BranchMembership.user_id == payload.user_id, BranchMembership.branch_id == branch_id))
    if member is None: member = BranchMembership(user_id=payload.user_id, branch_id=branch_id, role=payload.role); db.add(member)
    else: member.role = payload.role
    db.commit(); db.refresh(member); return member


@router.delete("/branches/{branch_id}/memberships/{user_id}", status_code=204)
def remove_membership(branch_id: UUID, user_id: UUID, user: User = Depends(current_user), db: Session = Depends(get_session)):
    branch = db.get(Branch, branch_id)
    if branch is None: raise HTTPException(404, "Branch not found")
    require_owner(db, user, branch.organization_id)
    member = db.scalar(select(BranchMembership).where(BranchMembership.user_id == user_id, BranchMembership.branch_id == branch_id))
    if member is None: raise HTTPException(404, "Membership not found")
    db.delete(member); db.commit(); return Response(status_code=204)


@router.get("/branches/{branch_id}/tables", response_model=list[TableOut])
def list_tables(branch_id: UUID, db: Session = Depends(get_session)):
    branch = db.get(Branch, branch_id)
    if branch is None or not branch.is_active or not branch.organization.is_active: raise HTTPException(404, "Branch not found")
    return list(db.scalars(select(CafeTable).where(CafeTable.branch_id == branch_id, CafeTable.is_active.is_(True)).order_by(CafeTable.table_code)))


@router.post("/branches/{branch_id}/tables", status_code=201, response_model=TableOut)
def create_table(branch_id: UUID, payload: TableIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    require_branch(db, user, branch_id, {"BRANCH_ADMIN"})
    if payload.operational_status not in {"ACTIVE", "CLEANING", "MAINTENANCE"}: raise HTTPException(422, "Invalid operational status")
    table = CafeTable(branch_id=branch_id, **payload.model_dump()); db.add(table)
    try:
        db.flush()
        db.add(RealtimeOutbox(branch_id=branch_id, event_type="TABLE_STATUS_CHANGED", payload={"branch_id": str(branch_id), "table_id": str(table.id), "status": table.operational_status}))
        db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409, "Table code already exists for this branch") from None
    db.refresh(table); return table


def _editable_table(table_id: UUID, user: User, db: Session) -> CafeTable:
    table = db.get(CafeTable, table_id)
    if table is None: raise HTTPException(404, "Table not found")
    require_branch(db, user, table.branch_id, {"BRANCH_ADMIN"})
    return table


@router.get("/tables/{table_id}", response_model=TableOut)
def get_table(table_id: UUID, db: Session = Depends(get_session)):
    table = db.get(CafeTable, table_id)
    if table is None or not table.is_active or not table.branch.is_active or not table.branch.organization.is_active: raise HTTPException(404, "Table not found")
    return table


@router.put("/tables/{table_id}", response_model=TableOut)
def update_table(table_id: UUID, payload: TablePatch, user: User = Depends(current_user), db: Session = Depends(get_session)):
    table = _editable_table(table_id, user, db)
    updates = payload.model_dump(exclude_unset=True)
    if any(value is None for value in updates.values()): raise HTTPException(422, "Table fields cannot be null")
    if "operational_status" in updates and updates["operational_status"] not in {"ACTIVE", "CLEANING", "MAINTENANCE"}: raise HTTPException(422, "Invalid operational status")
    for key, value in updates.items(): setattr(table, key, value)
    db.add(RealtimeOutbox(branch_id=table.branch_id, event_type="TABLE_STATUS_CHANGED", payload={"branch_id": str(table.branch_id), "table_id": str(table.id), "status": table.operational_status, "is_active": table.is_active}))
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409, "Table code already exists for this branch") from None
    db.refresh(table); return table


@router.delete("/tables/{table_id}", status_code=204)
def deactivate_table(table_id: UUID, user: User = Depends(current_user), db: Session = Depends(get_session)):
    table = _editable_table(table_id, user, db); table.is_active = False
    db.add(RealtimeOutbox(branch_id=table.branch_id, event_type="TABLE_STATUS_CHANGED", payload={"branch_id": str(table.branch_id), "table_id": str(table.id), "status": table.operational_status, "is_active": False}))
    db.commit(); return Response(status_code=204)


@router.patch("/tables/{table_id}/operational-status", response_model=TableOut)
def update_table_status(table_id: UUID, status: str = Query(...), user: User = Depends(current_user), db: Session = Depends(get_session)):
    table = _editable_table(table_id, user, db)
    if status not in {"ACTIVE", "CLEANING", "MAINTENANCE"}: raise HTTPException(422, "Invalid operational status")
    table.operational_status = status
    db.add(RealtimeOutbox(branch_id=table.branch_id, event_type="TABLE_STATUS_CHANGED", payload={"branch_id": str(table.branch_id), "table_id": str(table.id), "status": status, "is_active": table.is_active}))
    db.commit(); db.refresh(table); return table


@router.get("/branches/{branch_id}/menus", response_model=list[MenuOut])
def list_menus(branch_id: UUID, db: Session = Depends(get_session)):
    branch = db.get(Branch, branch_id)
    if branch is None or not branch.is_active or not branch.organization.is_active: raise HTTPException(404, "Branch not found")
    return list(db.scalars(select(MenuItem).where(MenuItem.branch_id == branch_id, MenuItem.is_available.is_(True)).order_by(MenuItem.name)))


@router.get("/branches/{branch_id}/menus/manage", response_model=list[MenuOut])
def list_menus_for_management(branch_id: UUID, user: User = Depends(current_user), db: Session = Depends(get_session)):
    require_branch(db, user, branch_id, {"BRANCH_ADMIN"})
    return list(db.scalars(select(MenuItem).where(MenuItem.branch_id == branch_id).order_by(MenuItem.name)))


@router.post("/branches/{branch_id}/menus", status_code=201, response_model=MenuOut)
def create_menu(branch_id: UUID, payload: MenuIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    require_branch(db, user, branch_id, {"BRANCH_ADMIN"})
    item = MenuItem(branch_id=branch_id, **payload.model_dump()); db.add(item); db.flush()
    db.add(RealtimeOutbox(branch_id=branch_id, event_type="MENU_CATALOG_CHANGED", payload={"branch_id": str(branch_id)}))
    db.commit(); db.refresh(item); return item


def _editable_menu(menu_id: UUID, user: User, db: Session) -> MenuItem:
    item = db.get(MenuItem, menu_id)
    if item is None: raise HTTPException(404, "Menu item not found")
    require_branch(db, user, item.branch_id, {"BRANCH_ADMIN"})
    return item


@router.get("/menus/{menu_id}", response_model=MenuOut)
def get_menu(menu_id: UUID, db: Session = Depends(get_session)):
    item = db.get(MenuItem, menu_id)
    if item is None or not item.is_available or not item.branch.is_active or not item.branch.organization.is_active: raise HTTPException(404, "Menu item not found")
    return item


@router.put("/menus/{menu_id}", response_model=MenuOut)
def update_menu(menu_id: UUID, payload: MenuPatch, user: User = Depends(current_user), db: Session = Depends(get_session)):
    item = _editable_menu(menu_id, user, db)
    updates = payload.model_dump(exclude_unset=True)
    if any(value is None for key, value in updates.items() if key != "description"): raise HTTPException(422, "Menu fields cannot be null")
    for key, value in updates.items(): setattr(item, key, value)
    db.add(RealtimeOutbox(branch_id=item.branch_id, event_type="MENU_CATALOG_CHANGED", payload={"branch_id": str(item.branch_id)}))
    db.commit(); db.refresh(item); return item


@router.delete("/menus/{menu_id}", status_code=204)
def deactivate_menu(menu_id: UUID, user: User = Depends(current_user), db: Session = Depends(get_session)):
    item = _editable_menu(menu_id, user, db); item.is_available = False
    db.add(RealtimeOutbox(branch_id=item.branch_id, event_type="MENU_CATALOG_CHANGED", payload={"branch_id": str(item.branch_id)}))
    db.commit(); return Response(status_code=204)
