"""Trusted local owner bootstrap; never exposed as a public API operation."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.business_logic.security import hash_password
from app.data_access.models import Organization, User


def provision_first_owner(db: Session, *, name: str, email: str, password: str, organization_name: str) -> tuple[User, Organization]:
    normalized_email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is not None and db.scalar(select(Organization.id).where(Organization.owner_id == user.id)) is not None:
        raise ValueError("This user already owns an organization")
    if user is None:
        user = User(name=name.strip(), email=normalized_email, password_hash=hash_password(password))
        db.add(user)
        db.flush()
    else:
        user.name = name.strip()
        user.password_hash = hash_password(password)
    organization = Organization(name=organization_name.strip(), owner_id=user.id)
    db.add(organization)
    db.flush()
    return user, organization
