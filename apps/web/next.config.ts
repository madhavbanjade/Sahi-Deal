import type { NextConfig } from "next";

import { STORE_IMAGES } from "./src/lib/image-hosts";

const nextConfig: NextConfig = {
  /* config options here */
  cacheComponents: true,
  partialPrefetching: true,
  images: {
    // Store photos are re-encoded as WebP by the image optimizer.
    formats: ["image/webp"],
    remotePatterns: STORE_IMAGES.map((p) => new URL(p)),
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
