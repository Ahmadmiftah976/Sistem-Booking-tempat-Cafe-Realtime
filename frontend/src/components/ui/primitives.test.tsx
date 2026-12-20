import { cleanup, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { afterEach } from "vitest";
import { Button, Dialog, Input, InlineError, StatusLabel } from "./primitives";

describe("base UI primitives", () => {
  afterEach(cleanup);
  it("exposes loading and disabled button states accessibly", () => {
    render(<><Button loading>Saving</Button><Button disabled>Unavailable</Button></>);
    expect((screen.getByRole("button", { name: "Saving" }) as HTMLButtonElement).disabled).toBe(true);
    expect(screen.getByRole("button", { name: "Saving" }).getAttribute("aria-busy")).toBe("true");
    expect((screen.getByRole("button", { name: "Unavailable" }) as HTMLButtonElement).disabled).toBe(true);
  });

  it("associates field validation and renders errors as alerts", () => {
    render(<><Input id="email" error="Enter a valid email address." /><InlineError title="Network error">Try again.</InlineError></>);
    expect(screen.getByRole("textbox").getAttribute("aria-describedby")).toBe("email-error");
    expect(screen.getByText("Enter a valid email address.").id).toBe("email-error");
    expect(screen.getByRole("alert").textContent).toContain("Network error");
  });

  it("communicates table status with text and supports keyboard focus", () => {
    render(<><StatusLabel status="RESERVED" /><Button>Continue</Button></>);
    expect(screen.getByText("Reserved").textContent).toBe("Reserved");
    (screen.getByRole("button", { name: "Continue" }) as HTMLButtonElement).focus();
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Continue" }));
  });

  it("provides a semantic dialog and close control", () => {
    render(<Dialog title="Confirm action" open><p>Review this action.</p></Dialog>);
    expect(screen.getByRole("dialog", { name: "Confirm action" }).hasAttribute("open")).toBe(true);
    expect(screen.getByRole("button", { name: "Close" }).getAttribute("type")).toBe("submit");
  });
});
