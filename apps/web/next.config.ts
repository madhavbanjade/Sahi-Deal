import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  /* config options here */
  cacheComponents: true,
  partialPrefetching: true,
  images: {
    // Store photos are re-encoded as WebP by the image optimizer.
    formats: ["image/webp"],
    // One entry per scraped store (apps/api scrapers): product images come from the store's own site.
    remotePatterns: [
      new URL("https://goldstarshoes.com/wp-content/uploads/**"),
      new URL("https://kapadaa.com/wp-content/uploads/**"),
      new URL("https://mudita.com.np/media/catalog/product/**"),
      new URL("https://prettyclickcosmetics.com/web/image/**"),
    ],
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
