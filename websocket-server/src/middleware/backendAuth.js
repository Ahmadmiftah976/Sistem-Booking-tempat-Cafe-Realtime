export function createBackendAuth({ backendApiUrl, ticketConsumerSecret = "", fetchImpl = fetch, timeoutMs = 3000 }) {
  async function request(path, token, body, internal = false) {
    if (typeof token !== "string" || token.length < 20 || token.length > 4096) return null;
    try {
      const response = await fetchImpl(`${backendApiUrl}${path}`, {
        method: body ? "POST" : "GET",
        headers: {
          authorization: `Bearer ${token}`,
          ...(body ? { "content-type": "application/json" } : {}),
          ...(internal && ticketConsumerSecret ? { "x-realtime-consumer-secret": ticketConsumerSecret } : {}),
        },
        body: body ? JSON.stringify(body) : undefined,
        signal: AbortSignal.timeout(timeoutMs),
      });
      if (!response.ok) return null;
      return await response.json();
    } catch {
      // Authentication fails closed; request details and raw tokens are never logged.
      return null;
    }
  }

  return {
    async authenticate(token, branchId) {
      if (typeof token === "string" && token.startsWith("rt_") && typeof branchId === "string") {
        const ticket = await request("/api/v1/realtime/ticket/consume", token, { ticket: token, branch_id: branchId }, true);
        if (!ticket || ticket.branch_id !== branchId || typeof ticket.session_token !== "string") return null;
        return { userId: ticket.user_id, sessionToken: ticket.session_token, branchId: ticket.branch_id };
      }
      const result = await request("/api/v1/realtime/session", token);
      return result && typeof result.user_id === "string" ? { userId: result.user_id } : null;
    },
    async authorizeBranch(token, branchId) {
      const result = await request("/api/v1/realtime/authorize-branch", token, { branch_id: branchId });
      if (!result || result.branch_id !== branchId || typeof result.access_scope !== "string") return null;
      return { scope: result.access_scope };
    },
  };
}
