import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { createServer } from "node:http";
import { once } from "node:events";
import { randomUUID } from "node:crypto";
import { resolve } from "node:path";
import test from "node:test";
import { io as createSocketClient } from "socket.io-client";
import { createClient as createRedisClient } from "redis";

import { createRealtimeServer } from "../src/server.js";
import { createRedisSubscriber } from "../src/adapters/redisSubscriber.js";

const enabled = process.env.CAFESEAT_REAL_REDIS_E2E === "1";
const projectRoot = resolve(process.cwd(), "..");
const python = resolve(projectRoot, ".venv", "Scripts", "python.exe");

function runBookingHelper(args) {
  const child = spawnSync(python, ["backend/scripts/verify_realtime_redis_e2e.py", ...args], {
    cwd: projectRoot,
    encoding: "utf8",
    env: process.env,
    timeout: 30000,
  });
  if (child.status !== 0) {
    const diagnosticLine = child.stderr.trim().split(/\r?\n/).at(-1);
    let diagnostic = { error_type: "IntegrationHelperError" };
    try { diagnostic = JSON.parse(diagnosticLine); } catch { /* Use a generic message on unexpected stderr. */ }
    throw new Error(`real Redis booking helper failed (${JSON.stringify(diagnostic)})`);
  }
  const line = child.stdout.trim().split(/\r?\n/).at(-1);
  return JSON.parse(line);
}

function waitFor(socket, eventName, timeoutMs = 8000) {
  return new Promise((resolveEvent, reject) => {
    const timer = setTimeout(() => reject(new Error(`timed out waiting for ${eventName}`)), timeoutMs);
    socket.once(eventName, (payload) => {
      clearTimeout(timer);
      resolveEvent(payload);
    });
  });
}

async function connectAndJoin(url, token, userId, branchId, clients) {
  const socket = createSocketClient(url, {
    autoConnect: false,
    auth: { token },
    reconnection: false,
    transports: ["websocket"],
  });
  clients.push(socket);
  const connected = once(socket, "connect");
  const joined = new Promise((resolveJoin) => {
    socket.once("connect", () => socket.emit("branch:join", { branch_id: branchId }, resolveJoin));
  });
  socket.connect();
  await connected;
  assert.equal((await joined).ok, true);
  return socket;
}

test("real Memurai Python outbox -> Redis -> Node Socket.IO -> isolated clients", {
  skip: !enabled && "set CAFESEAT_REAL_REDIS_E2E=1 to run against real Redis and cafeseat_test",
}, async (t) => {
  const redisUrl = process.env.REDIS_URL;
  assert.ok(redisUrl, "REDIS_URL must be configured for this opt-in integration test");
  const channel = `cafeseat:test:milestone5:${randomUUID()}`;
  const clientName = `cafeseat-m5-e2e-${randomUUID()}`;
  const logs = [];
  const clients = [];
  const subscriber = createRedisSubscriber({
    redisUrl,
    channel,
    clientName,
    logger: (...entry) => logs.push(entry),
  });
  const httpServer = createServer();
  const tokens = new Map([
    ["realtime-e2e-token-customer-a-000000000000", "10000000-0000-4000-8000-000000000001"],
    ["realtime-e2e-token-customer-b-000000000000", "10000000-0000-4000-8000-000000000002"],
  ]);
  let targetBranch;
  let foreignBranch = randomUUID();
  const realtime = createRealtimeServer({
    httpServer,
    config: {
      corsOrigins: ["http://localhost:3000"],
      heartbeatIntervalMs: 5000,
      authRevalidateIntervalMs: 30000,
    },
    authenticateToken: async (token) => tokens.has(token) ? { userId: tokens.get(token) } : null,
    authorizeBranch: async (token, branchId) => {
      if (token === "realtime-e2e-token-customer-a-000000000000" && branchId === targetBranch) return { scope: "CUSTOMER" };
      if (token === "realtime-e2e-token-customer-b-000000000000" && branchId === foreignBranch) return { scope: "CUSTOMER" };
      return null;
    },
    redisSubscriber: subscriber,
    logger: (...entry) => logs.push(entry),
  });
  t.after(async () => {
    for (const socket of clients) socket.disconnect();
    await realtime.close();
  });

  const redisAdmin = createRedisClient({ url: redisUrl });
  await redisAdmin.connect();
  t.after(async () => { if (redisAdmin.isOpen) await redisAdmin.quit(); });
  assert.equal(await redisAdmin.ping(), "PONG");

  const prepared = runBookingHelper(["prepare"]);
  targetBranch = prepared.branch_id;
  await subscriber.waitUntilSubscribed(10000);
  await new Promise((resolveListen) => httpServer.listen(0, "127.0.0.1", resolveListen));
  const url = `http://127.0.0.1:${httpServer.address().port}`;

  const a = await connectAndJoin(url, "realtime-e2e-token-customer-a-000000000000", tokens.get("realtime-e2e-token-customer-a-000000000000"), targetBranch, clients);
  const aTab = await connectAndJoin(url, "realtime-e2e-token-customer-a-000000000000", tokens.get("realtime-e2e-token-customer-a-000000000000"), targetBranch, clients);
  const b = await connectAndJoin(url, "realtime-e2e-token-customer-b-000000000000", tokens.get("realtime-e2e-token-customer-b-000000000000"), foreignBranch, clients);
  assert.deepEqual(realtime.presence.branchCounts(targetBranch), { active_connections: 2, unique_online_users: 1 });
  assert.deepEqual(realtime.presence.globalCounts(), { active_connections: 3, unique_online_users: 2 });

  const receivedA = [];
  const receivedATab = [];
  const receivedB = [];
  a.on("BOOKING_CONFIRMED", (payload) => receivedA.push(payload));
  aTab.on("BOOKING_CONFIRMED", (payload) => receivedATab.push(payload));
  b.on("BOOKING_CONFIRMED", (payload) => receivedB.push(payload));
  const published = runBookingHelper(["publish", prepared.booking_id, "--channel", channel]);
  assert.equal(published.real_redis_publish_succeeded, true);
  assert.equal(published.rollback_left_no_event, true);
  assert.equal(published.redis_failure_deferred, true);
  const [messageA, messageATab] = await Promise.all([
    receivedA[0] ? Promise.resolve(receivedA[0]) : waitFor(a, "BOOKING_CONFIRMED"),
    receivedATab[0] ? Promise.resolve(receivedATab[0]) : waitFor(aTab, "BOOKING_CONFIRMED"),
  ]);
  assert.equal(messageA.event_id, published.event_id);
  assert.equal(messageATab.event_id, published.event_id);
  assert.equal(messageA.branch_id, targetBranch);
  assert.equal(messageA.status, "RESERVED");
  assert.equal(receivedB.length, 0);

  await redisAdmin.publish(channel, JSON.stringify(messageA));
  await new Promise((resolveDelay) => setTimeout(resolveDelay, 300));
  assert.equal(receivedA.length, 1, "duplicate Redis delivery must be deduplicated");
  assert.equal(receivedATab.length, 1, "duplicate Redis delivery must be deduplicated for every room client");
  assert.equal(receivedB.length, 0, "foreign branch remains isolated");
  assert.ok(logs.some(([, eventName]) => eventName === "redis_duplicate_ignored"));

  const firstHeartbeat = await waitFor(a, "SERVER_HEARTBEAT", 7000);
  const secondHeartbeat = await waitFor(a, "SERVER_HEARTBEAT", 7000);
  const heartbeatInterval = Date.parse(secondHeartbeat.timestamp) - Date.parse(firstHeartbeat.timestamp);
  assert.ok(heartbeatInterval >= 4900 && heartbeatInterval <= 5300, `heartbeat interval was ${heartbeatInterval} ms`);

  const reducedPresence = waitFor(a, "ONLINE_USERS_UPDATED");
  aTab.disconnect();
  const reduced = await reducedPresence;
  assert.deepEqual(
    { active_connections: reduced.active_connections, unique_online_users: reduced.unique_online_users },
    { active_connections: 1, unique_online_users: 1 },
  );
  assert.deepEqual(realtime.presence.branchCounts(targetBranch), { active_connections: 1, unique_online_users: 1 });

  // Force-close only the Redis connection created by this test; no Redis keys or other clients are touched.
  const beforeReconnect = subscriber.subscriptionCount;
  const clientsList = await redisAdmin.sendCommand(["CLIENT", "LIST"]);
  const ownClient = clientsList.split(/\r?\n/).find((line) => line.includes(`name=${clientName}`));
  assert.ok(ownClient, "test subscriber must be identifiable by its unique client name");
  const redisClientId = /(?:^| )id=(\d+)/.exec(ownClient)?.[1];
  assert.ok(redisClientId);
  assert.equal(Number(await redisAdmin.sendCommand(["CLIENT", "KILL", "ID", redisClientId])), 1);
  await subscriber.waitUntilSubscribed(15000, beforeReconnect);
  assert.ok(subscriber.subscriptionCount > beforeReconnect, "subscriber must reconnect and subscribe again");
  assert.ok(logs.some(([, eventName]) => eventName === "redis_connection_error" || eventName === "redis_connection_ended"));
  assert.equal(await redisAdmin.ping(), "PONG", "recovery must leave the Memurai server available");

  const reconnectedTab = await connectAndJoin(url, "realtime-e2e-token-customer-a-000000000000", tokens.get("realtime-e2e-token-customer-a-000000000000"), targetBranch, clients);
  const secondBooking = runBookingHelper(["prepare", "--branch-id", targetBranch, "--start-offset-days", "1"]);
  const secondPublished = runBookingHelper(["publish", secondBooking.booking_id, "--channel", channel]);
  const afterReconnectEvent = receivedA.find((event) => event.event_id === secondPublished.event_id)
    ?? await waitFor(a, "BOOKING_CONFIRMED");
  assert.equal(afterReconnectEvent.event_id, secondPublished.event_id);
  const resynced = runBookingHelper(["snapshot", secondBooking.booking_id]);
  assert.equal(resynced.confirmed_table_absent_from_available_snapshot, true);
  assert.deepEqual(realtime.presence.branchCounts(targetBranch), { active_connections: 2, unique_online_users: 1 });
  assert.equal(reconnectedTab.connected, true);
});
