/** Convert a local wall-clock date/time in an IANA zone to an ISO instant. */
export function zonedDateTimeToIso(date:string,time:string,zone:string):string{
 if(!/^\d{4}-\d{2}-\d{2}$/.test(date)||!/^\d{2}:\d{2}$/.test(time))throw new Error("Choose a valid date and time.");
 const [year,month,day]=date.split("-").map(Number);const [hour,minute]=time.split(":").map(Number);const target=Date.UTC(year,month-1,day,hour,minute);
 const fmt=new Intl.DateTimeFormat("en-CA",{timeZone:zone,year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",hourCycle:"h23"});
 const parts=()=>Object.fromEntries(fmt.formatToParts(new Date(target)).map(p=>[p.type,p.value]));let p=parts();const represented=Date.UTC(Number(p.year),Number(p.month)-1,Number(p.day),Number(p.hour),Number(p.minute));const instant=target+(target-represented);p=Object.fromEntries(fmt.formatToParts(new Date(instant)).map(v=>[v.type,v.value]));
 if(Number(p.year)!==year||Number(p.month)!==month||Number(p.day)!==day||Number(p.hour)!==hour||Number(p.minute)!==minute)throw new Error("This local time is not valid in the branch timezone.");return new Date(instant).toISOString();
}
export function formatInstantInZone(instant:string,zone:string):string{
 const date=new Date(instant);if(!Number.isFinite(date.getTime()))throw new Error("Invalid booking timestamp.");
 return new Intl.DateTimeFormat("en-GB",{dateStyle:"medium",timeStyle:"short",timeZone:zone}).format(date);
}

