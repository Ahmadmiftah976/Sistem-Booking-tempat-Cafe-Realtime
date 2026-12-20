function normalizeBaseUrl(value: string | undefined, fallback: string): string {
  return (value?.trim() || fallback).replace(/\/$/, "");
}

export const serverConfig = Object.freeze({
  apiBaseUrl: normalizeBaseUrl(process.env.CAFESEAT_API_BASE_URL, "http://localhost:8000"),
  websocketUrl: normalizeBaseUrl(process.env.CAFESEAT_WEBSOCKET_URL, "http://localhost:3001"),
  environment: process.env.NODE_ENV ?? "development",
});
