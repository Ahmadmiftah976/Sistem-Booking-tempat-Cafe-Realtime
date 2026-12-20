import { NextResponse } from "next/server";
import { readSession } from "@/lib/server/session";
export async function GET(){try{const session=await readSession();return session?NextResponse.json({user:session.user}):NextResponse.json({detail:"Authentication required."},{status:401});}catch{return NextResponse.json({detail:"The service could not be reached."},{status:503});}}
