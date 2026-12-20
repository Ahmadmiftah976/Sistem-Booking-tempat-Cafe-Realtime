import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  poweredByHeader: false,
  agentRules: false,
  allowedDevOrigins: ["localhost"],
  distDir: ".next-build",
  experimental: { turbopackPluginRuntimeStrategy: "workerThreads", agentUpgrade: false },
};

export default nextConfig;
