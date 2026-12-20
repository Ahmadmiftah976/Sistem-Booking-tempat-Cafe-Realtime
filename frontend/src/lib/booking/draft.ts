export type BookingDraft={version:1;branchId:string;date:string;start:string;end:string;guests:number;table:string;qty:Record<string,number>;savedAt:number;expiresAt:number};
const KEY="cafeseat-booking-draft";const MAX_AGE=30*60*1000;
export function saveDraft(storage:Storage,draft:Omit<BookingDraft,"version"|"expiresAt">){storage.setItem(KEY,JSON.stringify({...draft,version:1,expiresAt:draft.savedAt+MAX_AGE}))}
export function readDraft(storage:Storage,branchId:string,now:number):BookingDraft|null{const raw=storage.getItem(KEY);if(!raw)return null;try{const d=JSON.parse(raw) as Partial<BookingDraft>;if(d.version!==1||typeof d.branchId!=="string"||typeof d.date!=="string"||typeof d.start!=="string"||typeof d.end!=="string"||typeof d.guests!=="number"||typeof d.table!=="string"||typeof d.savedAt!=="number"||typeof d.expiresAt!=="number"||!d.qty||typeof d.qty!=="object")throw Error();if(d.branchId!==branchId||now>d.expiresAt||now<d.savedAt)throw Error();return d as BookingDraft}catch{storage.removeItem(KEY);return null}}
export function clearDraft(storage:Storage){storage.removeItem(KEY)}
export function timestampNow(){return Date.now()}
