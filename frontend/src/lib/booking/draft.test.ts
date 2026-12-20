import {describe,it,expect} from "vitest";import {clearDraft,readDraft,saveDraft,type BookingDraft} from "./draft";
function storage(){const m=new Map<string,string>();return{get length(){return m.size},clear:()=>m.clear(),key:(i:number)=>Array.from(m.keys())[i]??null,getItem:(k:string)=>m.get(k)??null,setItem:(k:string,v:string)=>{m.set(k,v)},removeItem:(k:string)=>{m.delete(k)}} as Storage}
const draft:Omit<BookingDraft,"version"|"expiresAt">={branchId:"branch-1",date:"2026-12-20",start:"18:00",end:"20:00",guests:2,table:"table-1",qty:{menu:2},savedAt:1000};
describe("booking draft",()=>{it("saves and restores matching valid draft",()=>{const s=storage();saveDraft(s,draft);expect(readDraft(s,"branch-1",2000)).toMatchObject(draft)});it("rejects expired or wrong branch draft",()=>{const s=storage();saveDraft(s,draft);expect(readDraft(s,"branch-1",31*60*1000)).toBeNull();saveDraft(s,draft);expect(readDraft(s,"branch-2",2000)).toBeNull()});it("clears malformed JSON",()=>{const s=storage();s.setItem("cafeseat-booking-draft","{");expect(readDraft(s,"branch-1",2000)).toBeNull();expect(s.getItem("cafeseat-booking-draft")).toBeNull()});it("clears draft",()=>{const s=storage();saveDraft(s,draft);clearDraft(s);expect(s.getItem("cafeseat-booking-draft")).toBeNull()})});



