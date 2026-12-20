import { redirect } from "next/navigation";
import { workspaceData } from "@/lib/server/workspace";
import { OperationsShell } from "@/components/operations/operations-shell";
import { AuditLogPanel } from "@/components/operations/audit-log-panel";

export const dynamic = "force-dynamic";

export default async function AuditLogsPage() {
  const data = await workspaceData();
  const isAllowed =
    data.permissions.owned_organizations.length > 0 ||
    Object.values(data.permissions.branch_roles).includes("BRANCH_ADMIN");
  if (!isAllowed) redirect("/account");
  return (
    <OperationsShell permissions={data.permissions}>
      <AuditLogPanel />
    </OperationsShell>
  );
}
