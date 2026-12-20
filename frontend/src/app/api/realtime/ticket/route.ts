import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { originIsAllowed, proxyApi, SESSION_COOKIE } from "@/lib/server/session";

const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
export async function POST(request: Request) {
  if (!originIsAllowed(request)) return NextResponse.json({ detail: "Request origin is not allowed." }, { status: 403 });
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  if (!token) return NextResponse.json({ detail: "Authentication required." }, { status: 401 });
  const body = await request.json().catch(() => null);
  if (!body || typeof body.branch_id !== "string" || !uuid.test(body.branch_id)) return NextResponse.json({ detail: "Invalid branch identifier." }, { status: 400 });
  try {
    const { data, response } = await proxyApi("/api/v1/realtime/ticket", token, { method: "POST", body: JSON.stringify({ branch_id: body.branch_id }) });
    return NextResponse.json(data ?? { detail: "Invalid service response." }, { status: response.status });
  } catch { return NextResponse.json({ detail: "Realtime service could not be reached." }, { status: 503 }); }
}
