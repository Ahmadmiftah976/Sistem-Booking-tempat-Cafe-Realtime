import { createServer } from "node:http";
import { randomUUID } from "node:crypto";
import { pathToFileURL } from "node:url";
import { Server } from "socket.io";

import { loadConfig } from "./config/index.js";
import { createBackendAuth } from "./middleware/backendAuth.js";
import { PresenceService } from "./services/presence.js";
import { createLogger } from "./services/logger.js";
import { attachBranchRooms, publicBranchRoom } from "./rooms/branchRooms.js";
import { createRedisEventGateway } from "./events/gateway.js";
import { createRedisSubscriber } from "./adapters/redisSubscriber.js";

export function createRealtimeServer({
  httpServer = createServer(),
  config = loadConfig(),
  authenticateToken,
  authorizeBranch,
  redisSubscriber = null,
  logger = createLogger(),
}) {
  const io = new Server(httpServer, {
    cors: {
      origin: config.corsOrigins,
      credentials: false,
      methods: ["GET", "POST"],
    },
    allowRequest(request, callback) {
      const origin = request.headers.origin;
      callback(null, !origin || config.corsOrigins.includes(origin));
    },
  });
  const presence = new PresenceService();
  const gateway = createRedisEventGateway({ io, logger });
  const rooms = attachBranchRooms({ io, presence, authenticateToken, authorizeBranch, logger });
  const connectionRates = new Map();
  let closed = false;

  io.use(async (socket, next) => {
    const ip = socket.handshake.address;
    const now = Date.now();
    const attempts = (connectionRates.get(ip) ?? []).filter((stamp) => now - stamp < 60_000);
    if (attempts.length >= 60) {
      logger("warn", "socket_connection_rate_limited", { reason: "per_ip_limit" });
      next(new Error("connection_rate_limited"));
      return;
    }
    attempts.push(now);
    connectionRates.set(ip, attempts);
    const ticket = socket.handshake.auth?.ticket;
    const branchId = socket.handshake.auth?.branch_id;
    const token = socket.handshake.auth?.token;
    const identity = await authenticateToken(ticket ?? token, branchId);
    if (!identity) {
      logger("warn", "socket_authentication_rejected", { reason: "invalid_or_expired_session" });
      next(new Error("unauthorized"));
      return;
    }
    socket.data.userId = identity.userId;
    socket.data.token = identity.sessionToken ?? token ?? ticket;
    socket.data.allowedBranchId = identity.branchId ?? null;
    socket.data.authRevalidateIntervalMs = config.authRevalidateIntervalMs;
    next();
  });

  const heartbeatTimer = setInterval(() => {
    const branchIds = new Set();
    for (const socket of io.of("/").sockets.values()) {
      for (const branchId of presence.branchesFor(socket.id)) branchIds.add(branchId);
    }
    for (const branchId of branchIds) {
      const counts = presence.branchCounts(branchId);
      io.to(`branch:${branchId}`).emit("SERVER_HEARTBEAT", {
        event_id: randomUUID(),
        event: "SERVER_HEARTBEAT",
        schema_version: 1,
        branch_id: branchId,
        timestamp: new Date().toISOString(),
        ...counts,
        global_active_connections: presence.globalCounts().active_connections,
        global_unique_online_users: presence.globalCounts().unique_online_users,
      });
      io.to(publicBranchRoom(branchId)).emit("SERVER_HEARTBEAT", {
        event_id: randomUUID(),
        event: "SERVER_HEARTBEAT",
        schema_version: 1,
        branch_id: branchId,
        timestamp: new Date().toISOString(),
        ...counts,
        global_active_connections: presence.globalCounts().active_connections,
        global_unique_online_users: presence.globalCounts().unique_online_users,
      });
      logger("debug", "server_heartbeat", { branch_id: branchId, ...counts });
    }
  }, config.heartbeatIntervalMs);
  heartbeatTimer.unref?.();

  if (redisSubscriber) redisSubscriber.setHandler(gateway.handleMessage);

  return {
    io,
    httpServer,
    presence,
    rooms,
    gateway,
    async close() {
      if (closed) return;
      closed = true;
      clearInterval(heartbeatTimer);
      if (redisSubscriber) await redisSubscriber.close();
      await new Promise((resolve) => io.close(resolve));
    },
  };
}

export async function startServer(config = loadConfig()) {
  const logger = createLogger();
  const auth = createBackendAuth({ backendApiUrl: config.backendApiUrl, ticketConsumerSecret: config.ticketConsumerSecret });
  const subscriber = createRedisSubscriber({
    redisUrl: config.redisUrl,
    channel: config.redisEventsChannel,
    logger,
  });
  const service = createRealtimeServer({
    config,
    authenticateToken: auth.authenticate,
    authorizeBranch: auth.authorizeBranch,
    redisSubscriber: subscriber,
    logger,
  });
  await new Promise((resolve, reject) => {
    service.httpServer.once("error", reject);
    service.httpServer.listen(config.port, "0.0.0.0", resolve);
  });
  logger("info", "server_listening", { port: config.port, heartbeat_interval_ms: config.heartbeatIntervalMs });
  return service;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  startServer().then((service) => {
    const shutdown = async () => {
      await service.close();
      process.exit(0);
    };
    process.once("SIGINT", shutdown);
    process.once("SIGTERM", shutdown);
  }).catch(() => {
    createLogger()("error", "server_start_failed", { error_type: "StartupError" });
    process.exitCode = 1;
  });
}
