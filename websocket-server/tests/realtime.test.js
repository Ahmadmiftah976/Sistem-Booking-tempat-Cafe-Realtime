import assert from "node:assert/strict";
import { createServer } from "node:http";
import { once } from "node:events";
import test from "node:test";
import { io as createClient } from "socket.io-client";

import { createRealtimeServer } from "../src/server.js";

const branchA = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
const branchB = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
const inactiveBranch = "cccccccc-cccc-4ccc-8ccc-cccccccccccc";
const userA = "11111111-1111-4111-8111-111111111111";
const userB = "22222222-2222-4222-8222-222222222222";

function waitFor(socket, event, timeoutMs = 7000) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error(`Timed out waiting for ${event}`)), timeoutMs);
    socket.once(event, (payload) => {
      clearTimeout(timer);
      resolve(payload);
    });
  });
}

async function createHarness({ authRevalidateIntervalMs = 30000 } = {}) {
  const logs = [];
  const httpServer = createServer();
  const tokens = new Map([
    ["token-user-a-abcdefghijklmnopqrstuvwxyz", userA],
    ["token-user-b-abcdefghijklmnopqrstuvwxyz", userB],
  ]);
  const subscriber = {
    handler: null,
    setHandler(callback) { this.handler = callback; },
    async close() {},
  };
  const realtime = createRealtimeServer({
    httpServer,
    config: {
      corsOrigins: ["http://localhost:3000"],
      heartbeatIntervalMs: 5000,
      authRevalidateIntervalMs,
    },
    authenticateToken: async (token) => tokens.has(token) ? { userId: tokens.get(token) } : null,
    authorizeBranch: async (token, branchId) => {
      if (!tokens.has(token) || branchId === inactiveBranch) return null;
      if (branchId === branchA && tokens.get(token) === userA) return { scope: "STAFF" };
      if (branchId === branchB && tokens.get(token) === userB) return { scope: "STAFF" };
      if (branchId === branchB && tokens.get(token) === userA) return { scope: "PUBLIC" };
      return null;
    },
    redisSubscriber: subscriber,
    logger: (...entry) => logs.push(entry),
  });
  await new Promise((resolve) => httpServer.listen(0, "127.0.0.1", resolve));
  const address = httpServer.address();
  const clients = [];
  function connect(token, branchId) {
    const socket = createClient(`http://127.0.0.1:${address.port}`, {
      autoConnect: false,
      auth: { token },
      reconnection: false,
      transports: ["websocket"],
    });
    clients.push(socket);
    socket.on("connect", () => {
      if (branchId) socket.emit("branch:join", { branch_id: branchId }, (ack) => {
        const waiter = socket.joinAckWaiters.shift();
        if (waiter) waiter(ack);
        else socket.joinAcks.push(ack);
      });
    });
    socket.joinAcks = [];
    socket.joinAckWaiters = [];
    socket.joinAcknowledgement = () => new Promise((resolve) => {
      const existing = socket.joinAcks.shift();
      if (existing) resolve(existing);
      else socket.joinAckWaiters.push(resolve);
    });
    socket.connect();
    return socket;
  }
  return {
    realtime,
    subscriber,
    logs,
    clients,
    connect,
    revoke(token) { tokens.delete(token); },
    async close() {
      for (const client of clients) client.disconnect();
      await realtime.close();
    },
  };
}

test("two clients get isolated branch events, presence counts, reconnect authorization and 5s heartbeats", async (t) => {
  const harness = await createHarness();
  t.after(() => harness.close());
  const a = harness.connect("token-user-a-abcdefghijklmnopqrstuvwxyz", branchA);
  const aTab = harness.connect("token-user-a-abcdefghijklmnopqrstuvwxyz", branchA);
  const b = harness.connect("token-user-b-abcdefghijklmnopqrstuvwxyz", branchB);
  const [aJoined, aTabJoined, bJoined] = await Promise.all([
    a.joinAcknowledgement(), aTab.joinAcknowledgement(), b.joinAcknowledgement(),
    once(a, "connect"), once(aTab, "connect"), once(b, "connect"),
  ]).then((values) => [values[0], values[1], values[2]]);
  assert.equal(aJoined.ok, true);
  assert.equal(aTabJoined.ok, true);
  assert.equal(bJoined.ok, true);

  const presenceA = waitFor(a, "ONLINE_USERS_UPDATED");
  harness.realtime.rooms.emitPresence(branchA);
  const counts = await presenceA;
  assert.equal(counts.active_connections, 2);
  assert.equal(counts.unique_online_users, 1);

  let aMessages = 0;
  let tabMessages = 0;
  let bMessages = 0;
  a.on("BOOKING_CONFIRMED", () => { aMessages += 1; });
  aTab.on("BOOKING_CONFIRMED", () => { tabMessages += 1; });
  b.on("BOOKING_CONFIRMED", () => { bMessages += 1; });
  const envelope = JSON.stringify({
    event_id: "33333333-3333-4333-8333-333333333333",
    event: "BOOKING_CONFIRMED",
    schema_version: 1,
    branch_id: branchA,
    table_id: "44444444-4444-4444-8444-444444444444",
    status: "RESERVED",
    start_at: "2027-01-01T10:00:00Z",
    end_at: "2027-01-01T12:00:00Z",
    timestamp: new Date().toISOString(),
    refresh_required: true,
  });
  assert.equal(harness.realtime.gateway.handleMessage(envelope), true);
  assert.equal(harness.realtime.gateway.handleMessage(envelope), false);
  await new Promise((resolve) => setTimeout(resolve, 50));
  assert.equal(aMessages, 1);
  assert.equal(tabMessages, 1);
  assert.equal(bMessages, 0);

  const denied = await new Promise((resolve) => b.emit("branch:join", { branch_id: branchA }, resolve));
  assert.deepEqual(denied, { ok: false, code: "BRANCH_ACCESS_DENIED" });
  const inactive = await new Promise((resolve) => b.emit("branch:join", { branch_id: inactiveBranch }, resolve));
  assert.deepEqual(inactive, { ok: false, code: "BRANCH_ACCESS_DENIED" });
  const malformed = await new Promise((resolve) => b.emit("branch:join", { room: `branch:${branchA}` }, resolve));
  assert.equal(malformed.code, "INVALID_BRANCH_ID");

  const heartbeatTimes = [];
  const collectHeartbeat = () => new Promise((resolve) => a.once("SERVER_HEARTBEAT", resolve));
  const firstWait = collectHeartbeat();
  heartbeatTimes.push(Date.parse((await firstWait).timestamp));
  const secondWait = collectHeartbeat();
  heartbeatTimes.push(Date.parse((await secondWait).timestamp));
  const interval = heartbeatTimes[1] - heartbeatTimes[0];
  assert.ok(interval >= 4900 && interval <= 5300, `expected about 5000ms, got ${interval}`);

  const reducedPresence = waitFor(a, "ONLINE_USERS_UPDATED");
  aTab.disconnect();
  const reduced = await reducedPresence;
  assert.equal(reduced.active_connections, 1);
  assert.equal(reduced.unique_online_users, 1);

  const reconnected = once(a, "connect");
  const joinedAgain = a.joinAcknowledgement();
  a.disconnect();
  a.connect();
  await reconnected;
  assert.equal((await joinedAgain).ok, true);
  assert.ok(harness.logs.some(([, event]) => event === "branch_room_joined"));
});

test("PUBLIC scope receives availability updates but not private staff operation events", async (t) => {
  const harness = await createHarness();
  t.after(() => harness.close());
  const staff = harness.connect("token-user-b-abcdefghijklmnopqrstuvwxyz", branchB);
  const publicClient = harness.connect("token-user-a-abcdefghijklmnopqrstuvwxyz", branchB);
  const [, , staffJoined, publicJoined] = await Promise.all([
    once(staff, "connect"), once(publicClient, "connect"),
    staff.joinAcknowledgement(), publicClient.joinAcknowledgement(),
  ]);
  assert.equal(staffJoined.access_scope, "STAFF");
  assert.equal(publicJoined.access_scope, "PUBLIC");

  let publicAvailability = 0;
  let publicCheckIn = 0;
  let staffCheckIn = 0;
  publicClient.on("BOOKING_CONFIRMED", () => { publicAvailability += 1; });
  publicClient.on("CUSTOMER_CHECKED_IN", () => { publicCheckIn += 1; });
  staff.on("CUSTOMER_CHECKED_IN", () => { staffCheckIn += 1; });
  const base = {
    schema_version: 1,
    branch_id: branchB,
    table_id: "44444444-4444-4444-8444-444444444444",
    timestamp: new Date().toISOString(),
    refresh_required: true,
  };
  assert.equal(harness.realtime.gateway.handleMessage(JSON.stringify({
    ...base,
    event_id: "66666666-6666-4666-8666-666666666666",
    event: "BOOKING_CONFIRMED",
    status: "RESERVED",
    start_at: "2027-01-01T10:00:00Z",
    end_at: "2027-01-01T12:00:00Z",
  })), true);
  assert.equal(harness.realtime.gateway.handleMessage(JSON.stringify({
    ...base,
    event_id: "55555555-5555-4555-8555-555555555555",
    event: "CUSTOMER_CHECKED_IN",
    status: "OCCUPIED",
  })), true);
  await new Promise((resolve) => setTimeout(resolve, 50));
  assert.equal(publicAvailability, 1);
  assert.equal(publicCheckIn, 0);
  assert.equal(staffCheckIn, 1);
});

test("handshake rejects invalid sessions without logging bearer tokens", async (t) => {
  const harness = await createHarness();
  t.after(() => harness.close());
  const unauthorized = harness.connect("raw-invalid-token-that-must-not-appear-in-logs", null);
  const [error] = await once(unauthorized, "connect_error");
  assert.equal(error.message, "unauthorized");
  assert.equal(JSON.stringify(harness.logs).includes("raw-invalid-token"), false);
});

test("a revoked backend session disconnects its active socket", async (t) => {
  const harness = await createHarness({ authRevalidateIntervalMs: 80 });
  t.after(() => harness.close());
  const token = "token-user-a-abcdefghijklmnopqrstuvwxyz";
  const socket = harness.connect(token, branchA);
  await Promise.all([once(socket, "connect"), socket.joinAcknowledgement()]);
  const disconnected = once(socket, "disconnect");
  harness.revoke(token);
  const [reason] = await disconnected;
  assert.equal(reason, "io server disconnect");
});
