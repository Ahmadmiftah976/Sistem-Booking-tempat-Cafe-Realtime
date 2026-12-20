import { NextResponse } from "next/server";
import { originIsAllowed, proxyApi, safeApiResponse, sessionCookie, type TokenResponse } from "@/lib/server/session";
import type { Permissions } from "@/lib/server/workspace";

function resolveDefaultRedirect(permissions: Permissions | undefined): string {
  if (!permissions) return "/account";
  if (permissions.owned_organizations.length > 0) return "/owner/dashboard";
  if (Object.keys(permissions.branch_roles).length > 0 || permissions.owned_branches.length > 0) {
    return "/staff/monitoring";
  }
  return "/account";
}

export async function POST(request: Request) {
  if (!originIsAllowed(request)) {
    return NextResponse.json({ detail: "Request origin is not allowed." }, { status: 403 });
  }
  const body = await request.json().catch(() => null);
  if (!body || typeof body !== "object") {
    return NextResponse.json({ detail: "Invalid request." }, { status: 400 });
  }
  try {
    const { data, response } = await proxyApi<TokenResponse>("/api/v1/auth/login", undefined, {
      method: "POST",
      body: JSON.stringify(body),
    });
    if (!response.ok || !data) return safeApiResponse(data, response.status);

    let defaultRedirect = "/account";
    try {
      const perms = await proxyApi<Permissions>("/api/v1/me/permissions", data.access_token);
      if (perms.response.ok) {
        defaultRedirect = resolveDefaultRedirect(perms.data);
      }
    } catch {
      defaultRedirect = "/account";
    }

    const result = NextResponse.json({ user: data.user, defaultRedirect });
    result.cookies.set(sessionCookie(data.access_token, data.expires_at));
    return result;
  } catch {
    return NextResponse.json({ detail: "The service could not be reached. Please try again." }, { status: 503 });
  }
}
