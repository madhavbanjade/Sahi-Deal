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
      new URL("https://calibershoes.com/wp-content/uploads/**"),
      new URL("https://brandhouse.com.np/cache/**"),
      new URL("https://cdn.hukut.com/**"),
      new URL("https://img.drz.lazcdn.com/**"),
      new URL("https://cgdigital.com.np/api/images/products/**"),
      new URL("https://smartdoko.com/storage/products/**"),
      new URL("https://vhandar.sgp1.cdn.digitaloceanspaces.com/**"),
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
