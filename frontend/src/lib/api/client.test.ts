import { afterEach, describe, expect, it, vi } from "vitest";
import { apiRequest } from "./client";

describe("apiRequest", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("sends JSON, auth and no-store defaults, then parses the response", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ ok: true }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    await expect(apiRequest<{ ok: boolean }>("/api/v1/branches", { method: "POST", body: "{}", token: "opaque" })).resolves.toEqual({ ok: true });
    const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    const headers = new Headers(init.headers);
    expect(headers.get("authorization")).toBe("Bearer opaque");
    expect(headers.get("content-type")).toBe("application/json");
    expect(init.cache).toBe("no-store");
  });

  it("normalizes API and network failures without exposing transport details", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: "Not allowed" }), { status: 403 })));
    await expect(apiRequest("/private")).rejects.toMatchObject({ name: "ApiError", status: 403, message: "Not allowed" });
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("socket host and internal detail")));
    await expect(apiRequest("/unavailable")).rejects.toMatchObject({ name: "ApiError", status: 0, code: "NETWORK_ERROR", message: "The service could not be reached. Please try again." });
  });

  it("rejects malformed paths before sending requests", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    await expect(apiRequest("api/branches")).rejects.toThrow(TypeError);
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("keeps the timeout active when a caller signal is supplied", async () => {
    const fetchMock = vi.fn((_url: string, init: RequestInit) => new Promise<Response>((_resolve, reject) => {
      init.signal?.addEventListener("abort", () => reject(new DOMException("Aborted", "AbortError")), { once: true });
    }));
    vi.stubGlobal("fetch", fetchMock);
    const caller = new AbortController();
    const request = apiRequest("/slow", { signal: caller.signal, timeoutMs: 5 });
    const assertion = expect(request).rejects.toMatchObject({ code: "TIMEOUT", message: "The request timed out. Please try again." });
    await new Promise((resolve) => setTimeout(resolve, 10));
    await assertion;
  });
});
