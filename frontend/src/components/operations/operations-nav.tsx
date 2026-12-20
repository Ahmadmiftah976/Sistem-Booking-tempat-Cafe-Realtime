"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { Permissions } from "@/lib/server/workspace";

export function OperationsNav({ permissions }: { permissions: Permissions }) {
  const pathname = usePathname();
  const staff = Object.keys(permissions.branch_roles).length > 0 || permissions.owned_branches.length > 0;
  const admin = Object.values(permissions.branch_roles).includes("BRANCH_ADMIN") || permissions.owned_branches.length > 0;
  const current = (href: string) => (pathname === href ? "page" : undefined);
  return <nav className="ops-nav" aria-label="Operations navigation">
    {staff && <><Link href="/staff/monitoring" aria-current={current("/staff/monitoring")}>Monitoring</Link><Link href="/staff/bookings" aria-current={current("/staff/bookings")}>Bookings</Link></>}
    {admin && <><Link href="/admin/tables" aria-current={current("/admin/tables")}>Tables</Link><Link href="/admin/menus" aria-current={current("/admin/menus")}>Menus</Link><Link href="/admin/dashboard" aria-current={current("/admin/dashboard")}>Branch reports</Link><Link href="/admin/audit-logs" aria-current={current("/admin/audit-logs")}>Audit logs</Link></>}
    {permissions.owned_organizations.length > 0 && <Link href="/owner/dashboard" aria-current={current("/owner/dashboard")}>Organization</Link>}
    <Link href="/account" aria-current={current("/account")}>Account</Link>
  </nav>;
}
