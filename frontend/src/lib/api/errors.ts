export type ApiFieldError = { field: string; message: string };

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code?: string,
    readonly fieldErrors: ApiFieldError[] = [],
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export async function normalizeApiError(response: Response): Promise<ApiError> {
  let body: unknown;
  try { body = await response.json(); } catch { body = null; }
  const value = body && typeof body === "object" ? body as Record<string, unknown> : {};
  const detail = typeof value.detail === "string" ? value.detail : undefined;
  const message = typeof value.message === "string" ? value.message : detail ?? `Request failed (${response.status})`;
  const code = typeof value.code === "string" ? value.code : undefined;
  const rawDetails = Array.isArray(value.detail) ? value.detail : Array.isArray(value.details) ? value.details : [];
  const fieldErrors = rawDetails.flatMap((item): ApiFieldError[] => {
    if (!item || typeof item !== "object") return [];
    const issue = item as Record<string, unknown>;
    const field = Array.isArray(issue.loc) ? issue.loc.filter((part) => part !== "body").join(".") : "request";
    return [{ field: field || "request", message: typeof issue.msg === "string" ? issue.msg : "Invalid value" }];
  });
  return new ApiError(message, response.status, code, fieldErrors);
}
