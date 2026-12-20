import{afterEach,it,expect,vi}from"vitest";import{cleanup,fireEvent,render,screen,waitFor}from"@testing-library/react";import{AuthForm,safeReturnPath}from"./auth-form";
const router={replace:vi.fn(),refresh:vi.fn()};let next:string|null="/cafes/branch#booking";vi.mock("next/navigation",()=>({useRouter:()=>router,useSearchParams:()=>new URLSearchParams(next?`next=${encodeURIComponent(next)}`:"")}));
afterEach(()=>{cleanup();vi.unstubAllGlobals();vi.clearAllMocks();next="/cafes/branch#booking"});
it("returns to an internal booking path only after successful login",async()=>{vi.stubGlobal("fetch",vi.fn().mockResolvedValue(new Response(JSON.stringify({user:{id:"u"}}))));render(<AuthForm mode="login"/>);fireEvent.change(screen.getByLabelText("Email"),{target:{value:"a@b.test"}});fireEvent.change(screen.getByLabelText("Password"),{target:{value:"x"}});fireEvent.click(screen.getByText("Sign in"));await waitFor(()=>expect(router.replace).toHaveBeenCalledWith("/cafes/branch#booking"));expect(router.refresh).toHaveBeenCalledTimes(1)});
it.each([{status:401,detail:"Invalid credentials"},{status:503,detail:"Server unavailable"}])("shows login error $detail and preserves draft",async({status,detail})=>{sessionStorage.setItem("cafeseat-booking-draft","draft-value");vi.stubGlobal("fetch",vi.fn().mockResolvedValue(new Response(JSON.stringify({detail}),{status})));render(<AuthForm mode="login"/>);fireEvent.change(screen.getByLabelText("Email"),{target:{value:"a@b.test"}});fireEvent.change(screen.getByLabelText("Password"),{target:{value:"x"}});fireEvent.click(screen.getByText("Sign in"));await waitFor(()=>expect(screen.getByRole("alert").textContent).toBe(detail));expect(router.replace).not.toHaveBeenCalled();expect(sessionStorage.getItem("cafeseat-booking-draft")).toBe("draft-value")});
it.each([null,"","https://evil.test","//evil.test/path","\\\\evil.test","not-a-path"]) ("rejects unsafe/empty return path %s",value=>expect(safeReturnPath(value)).toBe("/account"));

it("toggles password visibility without submitting the form",()=>{
 vi.stubGlobal("fetch",vi.fn());
 render(<AuthForm mode="login"/>);
 const password=screen.getByLabelText("Password") as HTMLInputElement;
 fireEvent.click(screen.getByRole("button",{name:"Show"}));
 expect(password.type).toBe("text");
 expect(screen.getByRole("button",{name:"Hide"}).getAttribute("aria-pressed")).toBe("true");
 expect(fetch).not.toHaveBeenCalled();
});

it("redirects owner to defaultRedirect when no next param is provided",async()=>{
 next=null;
 vi.stubGlobal("fetch",vi.fn().mockResolvedValue(new Response(JSON.stringify({user:{id:"o1"},defaultRedirect:"/owner/dashboard"}))));
 render(<AuthForm mode="login"/>);
 fireEvent.change(screen.getByLabelText("Email"),{target:{value:"owner@ngopiyuks.com"}});
 fireEvent.change(screen.getByLabelText("Password"),{target:{value:"ngopiyuks123"}});
 fireEvent.click(screen.getByRole("button",{name:"Sign in"}));
 await waitFor(()=>expect(router.replace).toHaveBeenCalledWith("/owner/dashboard"));
 expect(router.refresh).toHaveBeenCalledTimes(1);
});

it("shows and disables the submit action while login is pending",async()=>{
 let finish!: (response:Response)=>void;
 const pending=new Promise<Response>(resolve=>{finish=resolve});
 vi.stubGlobal("fetch",vi.fn(()=>pending));
 render(<AuthForm mode="login"/>);
 fireEvent.change(screen.getByLabelText("Email"),{target:{value:"a@b.test"}});
 fireEvent.change(screen.getByLabelText("Password"),{target:{value:"x"}});
 fireEvent.click(screen.getByRole("button",{name:"Sign in"}));
 const submit=screen.getByRole("button",{name:"Please wait…"}) as HTMLButtonElement;
 expect(submit.disabled).toBe(true);
 finish(new Response(JSON.stringify({user:{id:"u"}})));
 await waitFor(()=>expect(router.replace).toHaveBeenCalledWith("/cafes/branch#booking"));
});
