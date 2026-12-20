import { OperationsWorkspace } from "@/components/operations/operations-workspace";
import { workspaceData } from "@/lib/server/workspace";
import { OperationsShell } from "@/components/operations/operations-shell";
import { redirect } from "next/navigation";
export default async function BranchDashboardPage() { const data = await workspaceData(); if (!Object.values(data.permissions.branch_roles).includes("BRANCH_ADMIN") && !data.permissions.owned_branches.length) redirect("/account"); return <OperationsShell permissions={data.permissions}><OperationsWorkspace mode="branch-report" branches={data.branches} organizations={data.organizations} websocketUrl={data.websocketUrl} /></OperationsShell>; }
