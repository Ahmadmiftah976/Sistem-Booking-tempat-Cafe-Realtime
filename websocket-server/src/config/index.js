import "dotenv/config";

function positiveInteger(value, fallback, name) {
  const parsed = Number.parseInt(value ?? "", 10);
  if (!Number.isInteger(parsed) || parsed <= 0) {
    if (value == null || value === "") return fallback;
    throw new Error(`${name} must be a positive integer`);
  }
  return parsed;
}

export function loadConfig(env = process.env) {
  const origins = (env.WS_CORS_ORIGINS ?? "http://localhost:3000")
    .split(",")
    .map((origin) => origin.trim())
    .filter(Boolean);
  return Object.freeze({
    port: positiveInteger(env.PORT, 3001, "PORT"),
    backendApiUrl: (env.BACKEND_API_URL ?? "http://127.0.0.1:8000").replace(/\/$/, ""),
    ticketConsumerSecret: env.WS_TICKET_CONSUMER_SECRET ?? "",
    redisUrl: env.REDIS_URL ?? "",
    redisEventsChannel: env.REDIS_EVENTS_CHANNEL ?? "cafeseat:realtime:events",
    corsOrigins: origins,
    heartbeatIntervalMs: positiveInteger(env.WS_HEARTBEAT_INTERVAL_MS, 5000, "WS_HEARTBEAT_INTERVAL_MS"),
    authRevalidateIntervalMs: positiveInteger(env.WS_AUTH_REVALIDATE_INTERVAL_MS, 30000, "WS_AUTH_REVALIDATE_INTERVAL_MS"),
  });
}
