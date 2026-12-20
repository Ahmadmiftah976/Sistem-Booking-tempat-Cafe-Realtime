import { ApiError, normalizeApiError } from "@/lib/api/errors";
import { serverConfig } from "@/lib/config/env";

type RequestOptions = Omit<RequestInit, "headers"> & {
  headers?: HeadersInit;
  token?: string;
  timeoutMs?: number;
};

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  if (!path.startsWith("/")) throw new TypeError("API path must start with /");
  const { token, timeoutMs = 8000, ...init } = options;
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("content-type")) headers.set("content-type", "application/json");
  if (token) headers.set("authorization", `Bearer ${token}`);
  const controller = new AbortController();
  let timedOut = false;
  const timer = setTimeout(() => { timedOut = true; controller.abort(); }, timeoutMs);
  const abortFromCaller = () => controller.abort(options.signal?.reason);
  if (options.signal?.aborted) abortFromCaller();
  else options.signal?.addEventListener("abort", abortFromCaller, { once: true });
  try {
    const response = await fetch(`${serverConfig.apiBaseUrl}${path}`, {
      ...init,
      headers,
      signal: controller.signal,
      cache: init.cache ?? "no-store",
    });
    if (!response.ok) throw await normalizeApiError(response);
    if (response.status === 204) return undefined as T;
    return await response.json() as T;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error instanceof TypeError) {
      throw new ApiError("The service could not be reached. Please try again.", 0, "NETWORK_ERROR");
    }
    if (error instanceof DOMException && error.name === "AbortError" && timedOut) {
      throw new ApiError("The request timed out. Please try again.", 0, "TIMEOUT");
    }
    if (options.signal?.aborted) throw new ApiError("The request was cancelled.", 0, "REQUEST_ABORTED");
    throw new ApiError("The service could not be reached. Please try again.", 0, "NETWORK_ERROR");
  } finally {
    clearTimeout(timer);
    options.signal?.removeEventListener("abort", abortFromCaller);
  }
}
