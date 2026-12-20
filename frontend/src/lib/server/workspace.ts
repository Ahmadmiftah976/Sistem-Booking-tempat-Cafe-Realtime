import { redirect } from "next/navigation";
import { proxyApi, readSession } from "@/lib/server/session";
import { serverConfig } from "@/lib/config/env";

export type Branch = { id: string; organization_id: string; name: string; address: string; timezone: string; is_active: boolean };
export type Organization = { id: string; name: string; is_active: boolean };
export type Permissions = { branch_roles: Record<string, "STAFF" | "BRANCH_ADMIN">; owned_branches: string[]; owned_organizations: string[] };

export async function workspaceData() {
  const session = await readSession().catch(() => null);
  if (!session) redirect("/login?next=%2Fstaff%2Fmonitoring");
  const [branchesResult, organizationsResult, permissionsResult] = await Promise.all([
    proxyApi<Branch[]>("/api/v1/branches"),
    proxyApi<Organization[]>("/api/v1/organizations"),
    proxyApi<Permissions>("/api/v1/me/permissions", session.token),
  ]);
  if (!branchesResult.response.ok || !organizationsResult.response.ok || !permissionsResult.response.ok) {
    return { branches: [] as Branch[], organizations: [] as Organization[], permissions: { branch_roles: {}, owned_branches: [], owned_organizations: [] } as Permissions, websocketUrl: serverConfig.websocketUrl };
  }
  const permissions = permissionsResult.data!;
  const allowed = new Set([...Object.keys(permissions.branch_roles), ...permissions.owned_branches]);
  return { branches: (branchesResult.data ?? []).filter((branch) => allowed.has(branch.id)), organizations: (organizationsResult.data ?? []).filter((org) => permissions.owned_organizations.includes(org.id)), permissions, websocketUrl: serverConfig.websocketUrl };
}
