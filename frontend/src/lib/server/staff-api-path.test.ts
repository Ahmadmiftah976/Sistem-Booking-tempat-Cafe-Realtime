import { describe, expect, it } from "vitest";
import { buildStaffReadPath } from "./staff-api-path";

const branchId = "ea963426-82c7-4ecf-ad50-f92cfbf3b03e";
const organizationId = "fee9152d-4c89-421e-bd7f-f4c34d1d99fc";

describe("staff read API paths", () => {
  it("forwards a local date to a branch report", () => {
    const result = buildStaffReadPath(new URLSearchParams(`report-branch=${branchId}&local_date=2026-12-20`));
    expect(result).toEqual({ kind: "path", value: `/api/v1/reports/branches/${branchId}?local_date=2026-12-20` });
  });

  it("forwards a local date to an organization report", () => {
    const result = buildStaffReadPath(new URLSearchParams(`report-organization=${organizationId}&local_date=2026-12-20`));
    expect(result).toEqual({ kind: "path", value: `/api/v1/reports/organizations/${organizationId}?local_date=2026-12-20` });
  });

  it("keeps booking pagination in the branch booking query", () => {
    const result = buildStaffReadPath(new URLSearchParams(`bookings=${branchId}&limit=200&offset=400`));
    expect(result).toEqual({ kind: "path", value: `/api/v1/branches/${branchId}/bookings?limit=200&offset=400` });
  });

  it("maps audit summary requests with optional limit", () => {
    expect(buildStaffReadPath(new URLSearchParams("audit-summary=1&limit=25"))).toEqual({
      kind: "path",
      value: "/api/v1/audit/summary?limit=25",
    });
  });

  it("rejects invalid identifiers and unknown operations", () => {
    expect(buildStaffReadPath(new URLSearchParams("report-organization=not-a-uuid")).kind).toBe("invalid-id");
    expect(buildStaffReadPath(new URLSearchParams("anything=value")).kind).toBe("unknown");
  });
});
