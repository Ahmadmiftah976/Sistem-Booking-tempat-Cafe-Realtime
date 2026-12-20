"use client";
import {useEffect,useState} from "react";
import Link from "next/link";
import {formatInstantInZone} from "@/lib/booking/time";
import {ReviewEvaluator} from "@/components/public/review-evaluator";
type Booking={id:string;booking_code:string;branch_id:string;table_id:string;guest_count:number;start_at:string;end_at:string;status:string;total_amount:string;items:{menu_name:string;quantity:number;unit_price:string;line_total:string}[];payment:{status:string;amount:string}|null};
type Branch={timezone:string};
export function BookingDetail({id}:{id:string}){
 const [booking,setBooking]=useState<Booking|null>(null);const [zone,setZone]=useState("");const [error,setError]=useState("");
 useEffect(()=>{let alive=true;void (async()=>{try{const r=await fetch(`/api/customer?booking=${id}`,{cache:"no-store"});const data=await r.json();if(!r.ok)throw Error(data.detail??"Booking unavailable.");const branchResponse=await fetch(`/api/customer?branch-info=${data.branch_id}`,{cache:"no-store"});const branch=await branchResponse.json() as Branch;if(!branchResponse.ok)throw Error("Branch timezone is unavailable.");if(alive){setBooking(data);setZone(branch.timezone)}}catch(e){if(alive)setError(e instanceof Error?e.message:"Booking unavailable.")}})();return()=>{alive=false}},[id]);
 if(error)return <section role="alert"><p>{error}</p><Link href="/account">Account</Link></section>;if(!booking||!zone)return <p>Loading booking…</p>;
 const confirmed=booking.status==="CONFIRMED";let schedule="";try{schedule=`${formatInstantInZone(booking.start_at,zone)} – ${formatInstantInZone(booking.end_at,zone)} (${zone})`}catch{schedule="Branch timezone is unavailable."}
 const formatIdr=(amount:string)=>new Intl.NumberFormat("id-ID",{style:"currency",currency:"IDR",maximumFractionDigits:0}).format(Number(amount));
 return <><section className="booking-detail"><p className={confirmed?"booking-confirmed":"booking-pending"}>{confirmed?"Confirmed by CafeSeat":`Booking status: ${booking.status}`}</p><h2>{booking.booking_code}</h2><p>Branch · {booking.branch_id}</p><p>Table · {booking.table_id} · {booking.guest_count} guests</p><p>{schedule}</p>{booking.items.map((item,index)=><p key={index}>{item.quantity} × {item.menu_name} · {formatIdr(item.line_total)}</p>)}<p>Payment · {booking.payment?.status??"No payment session"}</p><strong>Total · {formatIdr(booking.total_amount)}</strong><p><Link href="/account">Booking history</Link></p></section>{(booking.status==="CONFIRMED"||booking.status==="CHECKED_IN"||booking.status==="COMPLETED")&&<ReviewEvaluator bookingId={booking.id}/>}</>;
}
