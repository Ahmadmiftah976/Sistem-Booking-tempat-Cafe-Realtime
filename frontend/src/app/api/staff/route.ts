import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { originIsAllowed, proxyApi, SESSION_COOKIE } from "@/lib/server/session";
import { buildStaffReadPath, isValidStaffId } from "@/lib/server/staff-api-path";
async function authToken() { return (await cookies()).get(SESSION_COOKIE)?.value; }
function result(data: unknown, status: number) { return NextResponse.json(data ?? { detail: "Invalid service response." }, { status }); }

export async function GET(request: Request) {
  const url = new URL(request.url); const token = await authToken();
  if (!token) return result({ detail: "Authentication required." }, 401);
  const target = buildStaffReadPath(url.searchParams);
  if (target.kind === "invalid-id") return result({ detail: "Invalid identifier." }, 400);
  if (target.kind === "unknown") return result({ detail: "Unknown staff API operation." }, 404);
  try { const { data, response } = await proxyApi(target.value, token); return result(data, response.status); }
  catch { return result({ detail: "The service could not be reached." }, 503); }
}

export async function POST(request: Request) {
  if (!originIsAllowed(request)) return result({ detail: "Request origin is not allowed." }, 403);
  const token = await authToken(); if (!token) return result({ detail: "Authentication required." }, 401);
  const url = new URL(request.url); const body = await request.json().catch(() => null);
  let path: string | null = null;
  for (const [key, suffix] of [["check-in", "check-in"], ["check-out", "check-out"], ["cleaning-complete", "cleaning-complete"]]) {
    const id = url.searchParams.get(key); if (id) { if (!isValidStaffId(id)) return result({ detail: "Invalid identifier." }, 400); path = suffix === "cleaning-complete" ? `/api/v1/tables/${id}/cleaning-complete` : `/api/v1/bookings/${id}/${suffix}`; break; }
  }
  const createTables = url.searchParams.get("tables");
  const createMenus = url.searchParams.get("menus");
  if (!path && createTables) { if (!isValidStaffId(createTables)) return result({ detail: "Invalid branch identifier." }, 400); path = `/api/v1/branches/${createTables}/tables`; }
  if (!path && createMenus) { if (!isValidStaffId(createMenus)) return result({ detail: "Invalid branch identifier." }, 400); path = `/api/v1/branches/${createMenus}/menus`; }
  if (!path) return result({ detail: "Unknown staff API operation." }, 404);
  try { const { data, response } = await proxyApi(path, token, { method: "POST", body: JSON.stringify(body) }); return result(data, response.status); }
  catch { return result({ detail: "The service could not be reached." }, 503); }
}

export async function PUT(request: Request) {
  if (!originIsAllowed(request)) return result({ detail: "Request origin is not allowed." }, 403);
  const token = await authToken(); if (!token) return result({ detail: "Authentication required." }, 401);
  const url = new URL(request.url); const id = url.searchParams.get("table") ?? url.searchParams.get("menu");
  if (!isValidStaffId(id)) return result({ detail: "Invalid identifier." }, 400);
  const kind = url.searchParams.has("table") ? "tables" : "menus";
  try { const { data, response } = await proxyApi(`/api/v1/${kind}/${id}`, token, { method: "PUT", body: JSON.stringify(await request.json()) }); return result(data, response.status); }
  catch { return result({ detail: "The service could not be reached." }, 503); }
}

export async function DELETE(request: Request) {
  if (!originIsAllowed(request)) return result({ detail: "Request origin is not allowed." }, 403);
  const token = await authToken(); if (!token) return result({ detail: "Authentication required." }, 401);
  const url = new URL(request.url); const id = url.searchParams.get("table") ?? url.searchParams.get("menu");
  if (!isValidStaffId(id)) return result({ detail: "Invalid identifier." }, 400);
  const kind = url.searchParams.has("table") ? "tables" : "menus";
  try { const { response } = await proxyApi(`/api/v1/${kind}/${id}`, token, { method: "DELETE" }); return response.status === 204 ? new NextResponse(null, { status: 204 }) : result(undefined, response.status); }
  catch { return result({ detail: "The service could not be reached." }, 503); }
}
