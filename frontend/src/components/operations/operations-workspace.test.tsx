import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { OperationsWorkspace } from "./operations-workspace";

const branch = { id: "branch-1", organization_id: "org-1", name: "Losari", address: "Makassar", timezone: "Asia/Makassar", is_active: true };
const booking = { id: "booking-1", booking_code: "CS-1", branch_id: "branch-1", table_id: "table-1", guest_count: 2, start_at: "2026-12-22T10:00:00Z", end_at: "2026-12-22T12:00:00Z", status: "CONFIRMED", total_amount: "24000.00", items: [{ menu_name: "Coffee", quantity: 1 }], payment: { status: "SUCCESS" } };
const table = { id: "table-1", branch_id: "branch-1", table_code: "T-01", capacity: 2, operational_status: "ACTIVE", is_active: true };

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe("staff operations workspace", () => {
  it("loads branch data and sends check-in to the backend before refreshing", async () => {
    const fetcher = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (init?.method === "POST") return new Response(JSON.stringify({ ...booking, status: "CHECKED_IN" }), { status: 200 });
      if (url.includes("bookings=")) return new Response(JSON.stringify([booking]));
      return new Response(JSON.stringify([table]));
    });
    vi.stubGlobal("fetch", fetcher);
    render(<OperationsWorkspace mode="bookings" branches={[branch]} organizations={[]} websocketUrl="http://127.0.0.1:3001" />);
    fireEvent.change(await screen.findByLabelText("Booking code"), { target: { value: "CS-1" } });
    expect(await screen.findByText("CS-1")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Confirm check-in" }));
    await waitFor(() => expect(screen.getByRole("status").textContent).toContain("Customer checked in"));
    expect(fetcher.mock.calls.filter((call) => call[1]?.method === "POST").map((call) => String(call[0]))).toEqual(["/api/staff?check-in=booking-1"]);
    expect(fetcher.mock.calls.filter((call) => String(call[0]).includes("bookings=")).length).toBe(2);
  });

  it("shows backend report counts and metric definitions", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ booking_counts: { CONFIRMED: 2 }, payment_counts: { SUCCESS: 2 }, table_snapshot: { available: 1 }, metric_definitions: { booking_counts: "Current backend status." } }))));
    render(<OperationsWorkspace mode="branch-report" branches={[branch]} organizations={[]} websocketUrl="http://127.0.0.1:3001" />);
    expect(await screen.findByText("Current backend status.")).toBeTruthy();
    expect(screen.getByText("CONFIRMED")).toBeTruthy();
    expect(screen.getByText("SUCCESS")).toBeTruthy();
  });
});
