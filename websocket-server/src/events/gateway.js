import { branchRoom, validateRedisEnvelope } from "../rooms/branchRooms.js";

export function createRedisEventGateway({ io, logger, now = () => Date.now(), maxEvents = 10_000, ttlMs = 600_000 }) {
  const seen = new Map();

  function prune() {
    const cutoff = now() - ttlMs;
    for (const [eventId, receivedAt] of seen) {
      if (receivedAt >= cutoff && seen.size <= maxEvents) break;
      seen.delete(eventId);
    }
  }

  function handleMessage(raw) {
    const event = validateRedisEnvelope(raw);
    if (!event) {
      logger("warn", "redis_event_rejected", { reason: "invalid_schema" });
      return false;
    }
    prune();
    if (seen.has(event.event_id)) {
      logger("info", "redis_duplicate_ignored", { event_id: event.event_id, event: event.event });
      return false;
    }
    seen.set(event.event_id, now());
    io.to(branchRoom(event.branch_id)).emit(event.event, event);
    logger("info", "branch_event_broadcast", {
      event_id: event.event_id,
      event: event.event,
      branch_id: event.branch_id,
    });
    return true;
  }

  return { handleMessage, seenCount: () => seen.size };
}
