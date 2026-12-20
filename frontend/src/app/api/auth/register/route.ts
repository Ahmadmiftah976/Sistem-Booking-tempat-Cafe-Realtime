import { NextResponse } from "next/server";
import { originIsAllowed, proxyApi, safeApiResponse, sessionCookie, type TokenResponse } from "@/lib/server/session";
export async function POST(request: Request) {
 if (!originIsAllowed(request)) return NextResponse.json({detail:"Request origin is not allowed."},{status:403});
 const body=await request.json().catch(()=>null); if(!body||typeof body!=="object")return NextResponse.json({detail:"Invalid request."},{status:400});
 try { const {data,response}=await proxyApi<TokenResponse>("/api/v1/auth/register",undefined,{method:"POST",body:JSON.stringify(body)}); if(!response.ok||!data)return safeApiResponse(data,response.status); const result=NextResponse.json({user:data.user},{status:response.status}); result.cookies.set(sessionCookie(data.access_token,data.expires_at)); return result; }
 catch { return NextResponse.json({detail:"The service could not be reached. Please try again."},{status:503}); }
}
