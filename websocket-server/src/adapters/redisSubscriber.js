import { createClient } from "redis";

export function createRedisSubscriber({ redisUrl, channel, logger, clientName = "cafeseat-realtime-subscriber" }) {
  if (!redisUrl) {
    logger("warn", "redis_subscriber_disabled", { reason: "REDIS_URL_not_configured" });
    return { setHandler() {}, waitUntilSubscribed: async () => {}, close: async () => {} };
  }

  const client = createClient({
    url: redisUrl,
    name: clientName,
    socket: {
      reconnectStrategy(retries) {
        return Math.min(250 * (2 ** Math.min(retries, 4)), 5000);
      },
    },
  });
  let handler;
  let subscribing = false;
  let subscribed = false;
  let subscriptions = 0;
  const subscriptionWaiters = new Set();

  async function subscribeIfReady() {
    if (!handler || !client.isReady || subscribing || subscribed) return;
    subscribing = true;
    try {
      await client.subscribe(channel, handler);
      subscribed = true;
      subscriptions += 1;
      logger("info", "redis_subscribed", { channel, subscription_number: subscriptions });
      for (const waiter of subscriptionWaiters) {
        if (subscriptions > waiter.afterCount) waiter.resolve(subscriptions);
      }
      for (const waiter of subscriptionWaiters) {
        if (subscriptions > waiter.afterCount) subscriptionWaiters.delete(waiter);
      }
    } catch (error) {
      logger("error", "redis_subscribe_failed", { channel, error_type: error?.constructor?.name ?? "RedisError" });
    } finally {
      subscribing = false;
    }
  }

  client.on("error", (error) => logger("error", "redis_connection_error", { error_type: error?.constructor?.name ?? "RedisError" }));
  client.on("ready", () => { void subscribeIfReady(); });
  client.on("reconnecting", () => { subscribed = false; });
  client.on("end", () => logger("warn", "redis_connection_ended"));
  client.connect().catch((error) => logger("error", "redis_initial_connect_failed", { error_type: error?.constructor?.name ?? "RedisError" }));

  return {
    setHandler(callback) {
      handler = callback;
      void subscribeIfReady();
    },
    async waitUntilSubscribed(timeoutMs = 5000, afterCount = 0) {
      if (subscribed && subscriptions > afterCount) return subscriptions;
      return new Promise((resolve, reject) => {
        const timer = setTimeout(() => {
          subscriptionWaiters.delete(waiter);
          reject(new Error("Redis subscription did not become ready in time"));
        }, timeoutMs);
        const waiter = { afterCount, resolve: (count) => {
          clearTimeout(timer);
          resolve(count);
        } };
        subscriptionWaiters.add(waiter);
      });
    },
    get subscriptionCount() { return subscriptions; },
    get clientName() { return clientName; },
    async close() {
      subscriptionWaiters.clear();
      if (client.isOpen) await client.quit().catch(() => client.disconnect());
    },
  };
}
