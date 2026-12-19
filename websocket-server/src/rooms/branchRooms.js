import { randomUUID } from "node:crypto";
import { joinRequestSchema, leaveRequestSchema, realtimeEventSchema } from "../events/contract.js";

export const branchRoom = (branchId) => `branch:${branchId}`;

export function attachBranchRooms({ io, presence, authenticateToken, authorizeBranch, logger }) {
  const joinRates = new Map();

  function emitPresence(branchId, eventName = "ONLINE_USERS_UPDATED") {
    const counts = presence.branchCounts(branchId);
    io.to(branchRoom(branchId)).emit(eventName, {
      event_id: randomUUID(),
      event: eventName,
      schema_version: 1,
      branch_id: branchId,
      timestamp: new Date().toISOString(),
      ...counts,
    });
  }

  function withinJoinRate(socketId) {
    const now = Date.now();
    const recent = (joinRates.get(socketId) ?? []).filter((stamp) => now - stamp < 60_000);
    if (recent.length >= 20) return false;
    recent.push(now);
    joinRates.set(socketId, recent);
    return true;
  }

  io.on("connection", (socket) => {
    presence.connect(socket.id, socket.data.userId);
    logger("info", "socket_connected", { connection_id: socket.id });
    const revalidateTimer = setInterval(async () => {
      const authenticated = await authenticateToken(socket.data.token);
      if (!authenticated || authenticated.userId !== socket.data.userId) {
        logger("warn", "socket_session_revoked", { connection_id: socket.id });
        socket.disconnect(true);
        return;
      }
      const branches = presence.branchesFor(socket.id);
      for (const branchId of branches) {
        const authorization = await authorizeBranch(socket.data.token, branchId);
        if (!authorization) {
          presence.leave(socket.id, branchId);
          await socket.leave(branchRoom(branchId));
          emitPresence(branchId);
          logger("warn", "branch_membership_revoked", { branch_id: branchId, connection_id: socket.id });
        }
      }
      // Each branch check revalidates both session status and current membership.
    }, socket.data.authRevalidateIntervalMs);

    socket.on("branch:join", async (input, acknowledge = () => {}) => {
      const parsed = joinRequestSchema.safeParse(input);
      if (!parsed.success || !withinJoinRate(socket.id)) {
        logger("warn", "branch_join_rejected", { connection_id: socket.id, reason: parsed.success ? "rate_limited" : "invalid_request" });
        acknowledge({ ok: false, code: parsed.success ? "RATE_LIMITED" : "INVALID_BRANCH_ID" });
        return;
      }
      const { branch_id: branchId } = parsed.data;
      const authorization = await authorizeBranch(socket.data.token, branchId);
      if (!authorization) {
        logger("warn", "branch_join_rejected", { connection_id: socket.id, branch_id: branchId, reason: "unauthorized" });
        acknowledge({ ok: false, code: "BRANCH_ACCESS_DENIED" });
        return;
      }
      await socket.join(branchRoom(branchId));
      const added = presence.join(socket.id, branchId);
      logger("info", "branch_room_joined", { connection_id: socket.id, branch_id: branchId, access_scope: authorization.scope });
      if (added) emitPresence(branchId);
      acknowledge({ ok: true, branch_id: branchId, access_scope: authorization.scope });
    });

    socket.on("branch:leave", async (input, acknowledge = () => {}) => {
      const parsed = leaveRequestSchema.safeParse(input);
      if (!parsed.success) {
        acknowledge({ ok: false, code: "INVALID_BRANCH_ID" });
        return;
      }
      const { branch_id: branchId } = parsed.data;
      const removed = presence.leave(socket.id, branchId);
      await socket.leave(branchRoom(branchId));
      if (removed) emitPresence(branchId);
      acknowledge({ ok: true, branch_id: branchId });
    });

    socket.on("error", () => logger("warn", "socket_error", { connection_id: socket.id }));
    socket.on("disconnect", (reason) => {
      clearInterval(revalidateTimer);
      joinRates.delete(socket.id);
      const branches = presence.disconnect(socket.id);
      for (const branchId of branches) emitPresence(branchId);
      logger("info", "socket_disconnected", { connection_id: socket.id, reason });
    });
  });

  return { emitPresence };
}

export function validateRedisEnvelope(raw) {
  try {
    const value = typeof raw === "string" ? JSON.parse(raw) : raw;
    const parsed = realtimeEventSchema.safeParse(value);
    return parsed.success ? parsed.data : null;
  } catch {
    return null;
  }
}
