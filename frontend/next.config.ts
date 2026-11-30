import path from "node:path";
import { fileURLToPath } from "node:url";
import type { NextConfig } from "next";

const frontendRoot = path.dirname(fileURLToPath(import.meta.url));

const naVercel = process.env.VERCEL === "1";

const nextConfig: NextConfig = naVercel
  ? {}
  : {
      output: "standalone",
      turbopack: {
        root: frontendRoot,
      },
      outputFileTracingRoot: frontendRoot,
    };

export default nextConfig;
