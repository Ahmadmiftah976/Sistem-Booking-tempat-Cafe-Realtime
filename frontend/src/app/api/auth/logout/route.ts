import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { originIsAllowed, proxyApi, SESSION_COOKIE } from "@/lib/server/session";
export async function POST(request:Request){if(!originIsAllowed(request))return NextResponse.json({detail:"Request origin is not allowed."},{status:403});const jar=await cookies();const token=jar.get(SESSION_COOKIE)?.value;try{if(token)await proxyApi("/api/v1/auth/logout",token,{method:"POST"});}catch{/* Browser logout still clears the local session. */}const result=NextResponse.json({ok:true});result.cookies.set({name:SESSION_COOKIE,value:"",httpOnly:true,secure:process.env.NODE_ENV==="production",sameSite:"lax",path:"/",maxAge:0});return result;}
