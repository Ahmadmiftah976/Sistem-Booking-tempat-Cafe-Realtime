import { OperationsWorkspace } from "@/components/operations/operations-workspace";
import { workspaceData } from "@/lib/server/workspace";
import { OperationsShell } from "@/components/operations/operations-shell";
import { redirect } from "next/navigation";
export default async function StaffBookingsPage() { const data = await workspaceData(); if (!data.branches.length) redirect("/account"); return <OperationsShell permissions={data.permissions}><OperationsWorkspace mode="bookings" branches={data.branches} organizations={data.organizations} websocketUrl={data.websocketUrl} /></OperationsShell>; }
