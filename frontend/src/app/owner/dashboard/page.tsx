import { OperationsWorkspace } from "@/components/operations/operations-workspace";
import { workspaceData } from "@/lib/server/workspace";
import { OperationsShell } from "@/components/operations/operations-shell";
import { redirect } from "next/navigation";
export default async function OwnerDashboardPage() { const data = await workspaceData(); if (!data.permissions.owned_organizations.length) redirect("/account"); return <OperationsShell permissions={data.permissions}><OperationsWorkspace mode="owner-report" branches={data.branches} organizations={data.organizations} websocketUrl={data.websocketUrl} /></OperationsShell>; }
