const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

export type StaffReadPath =
  | { kind: "path"; value: string }
  | { kind: "invalid-id" }
  | { kind: "unknown" };

export function isValidStaffId(value: string | null): value is string {
  return !!value && uuid.test(value);
}

export function buildStaffReadPath(params: URLSearchParams): StaffReadPath {
  if (params.get("audit-summary") === "1") {
    const query = new URLSearchParams();
    const limit = params.get("limit");
    if (limit && /^\d+$/.test(limit)) query.set("limit", limit);
    return { kind: "path", value: `/api/v1/audit/summary${query.size ? `?${query}` : ""}` };
  }
  for (const key of ["bookings", "tables", "menus", "report-branch", "report-organization"]) {
    const id = params.get(key);
    if (!id) continue;
    if (!isValidStaffId(id)) return { kind: "invalid-id" };
    const suffix = key === "bookings" ? `/branches/${id}/bookings`
      : key === "tables" ? `/branches/${id}/tables`
        : key === "menus" ? `/branches/${id}/menus/manage`
          : key === "report-branch" ? `/reports/branches/${id}`
            : `/reports/organizations/${id}`;
    const query = new URLSearchParams();
    for (const field of ["start_at", "end_at", "local_date"]) {
      const value = params.get(field);
      if (value) query.set(field, value);
    }
    if (key === "bookings") {
      for (const field of ["limit", "offset"]) {
        const value = params.get(field);
        if (value && /^\d+$/.test(value)) query.set(field, value);
      }
    }
    return { kind: "path", value: `/api/v1${suffix}${query.size ? `?${query}` : ""}` };
  }
  return { kind: "unknown" };
}
