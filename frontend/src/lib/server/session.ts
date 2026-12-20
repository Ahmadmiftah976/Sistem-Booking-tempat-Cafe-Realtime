import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { serverConfig } from "@/lib/config/env";
export const SESSION_COOKIE = "cafeseat_session";
export type TokenResponse = { access_token: string; expires_at: string; user: { id: string; name: string; email: string; created_at: string } };
export type UserResponse = { id:string;name:string;email:string;created_at:string };
export async function proxyApi<T>(path: string, token?: string, init?: RequestInit): Promise<{ data?: T; response: Response }> {
 const headers = new Headers(init?.headers); if (init?.body) headers.set("content-type", "application/json"); if (token) headers.set("authorization", `Bearer ${token}`);
 const response = await fetch(`${serverConfig.apiBaseUrl}${path}`, { ...init, headers, cache: "no-store", signal: AbortSignal.timeout(8000) });
 if (response.status === 204) return { response }; return { data: await response.json().catch(() => undefined) as T | undefined, response };
}
export function safeApiResponse(data: unknown, status: number) { return NextResponse.json(data ?? { detail: "Invalid service response." }, { status }); }
export function originIsAllowed(request: Request) {
 const origin=request.headers.get("origin");const host=request.headers.get("host");
 if(!origin||!host)return false;
 const forwarded=request.headers.get("x-forwarded-proto")?.split(",")[0]?.trim();
 const protocol=forwarded||new URL(request.url).protocol.replace(":","");
 try{return new URL(origin).origin===`${protocol}://${host}`}catch{return false}
}
export async function readSession() {
 const token = (await cookies()).get(SESSION_COOKIE)?.value; if (!token) return null;
 const { data, response } = await proxyApi<UserResponse>("/api/v1/me", token); if (!response.ok || !data) return null; return { token, user: data };
}
export function sessionCookie(token: string, expiresAt: string) { const expires = new Date(expiresAt); return { name: SESSION_COOKIE, value: token, httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax" as const, path: "/", expires, maxAge: Math.max(0, Math.floor((expires.getTime()-Date.now())/1000)) }; }
