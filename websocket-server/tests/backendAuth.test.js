import assert from "node:assert/strict";
import test from "node:test";
import { createBackendAuth } from "../src/middleware/backendAuth.js";
import { ticketAllowsBranch } from "../src/rooms/branchRooms.js";

test("scoped realtime ticket is consumed server-to-server and returns an internal session for revalidation", async () => {
  let request;
  const auth = createBackendAuth({ backendApiUrl: "http://api.test", ticketConsumerSecret: "internal-secret", fetchImpl: async (url, init) => {
    request = { url, init };
    return new Response(JSON.stringify({ user_id: "user-1", branch_id: "branch-1", session_token: "opaque-backend-session" }), { status: 200 });
  } });
  const identity = await auth.authenticate("rt_one-time-ticket-with-valid-length", "branch-1");
  assert.deepEqual(identity, { userId: "user-1", sessionToken: "opaque-backend-session", branchId: "branch-1" });
  assert.equal(request.url, "http://api.test/api/v1/realtime/ticket/consume");
  assert.equal(request.init.headers["x-realtime-consumer-secret"], "internal-secret");
  assert.equal(request.init.headers.authorization, "Bearer rt_one-time-ticket-with-valid-length");
  assert.equal(JSON.parse(request.init.body).branch_id, "branch-1");
});

test("ticket for another branch fails closed", async () => {
  const auth = createBackendAuth({ backendApiUrl: "http://api.test", ticketConsumerSecret: "internal-secret", fetchImpl: async () => new Response(JSON.stringify({ branch_id: "branch-other" }), { status: 200 }) });
  assert.equal(await auth.authenticate("rt_one-time-ticket-with-valid-length", "branch-1"), null);
});

test("ticket room scope permits its branch and rejects other branches", () => {
  assert.equal(ticketAllowsBranch("branch-1", "branch-1"), true);
  assert.equal(ticketAllowsBranch("branch-1", "branch-2"), false);
});
