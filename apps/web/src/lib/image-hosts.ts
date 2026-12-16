/**
 * Where store photos may come from: one entry per scraped store, ending in `/**`. `next.config.ts`
 * builds `images.remotePatterns` from it, and `ProductShot` shows "No photo" for anything else,
 * since next/image throws on an unlisted host and would take the whole page down.
 */
export const STORE_IMAGES = [
  "https://brandhouse.com.np/cache/**",
  "https://calibershoes.com/wp-content/uploads/**",
  "https://cdn.hukut.com/**",
  "https://cgdigital.com.np/api/images/products/**",
  "https://goldstarshoes.com/wp-content/uploads/**",
  "https://img.drz.lazcdn.com/**",
  "https://kapadaa.com/wp-content/uploads/**",
  "https://mudita.com.np/media/catalog/product/**",
  "https://prettyclickcosmetics.com/web/image/**",
  "https://smartdoko.com/storage/products/**",
  "https://vhandar.sgp1.cdn.digitaloceanspaces.com/**",
];

/** Whether next/image will accept `src`: under a listed path, with no query (as Next requires). */
export function isStoreImage(src: string): boolean {
  if (!URL.canParse(src)) return false;
  const url = new URL(src);
  const bare = `${url.origin}${url.pathname}`;
  return (
    url.search === "" &&
    STORE_IMAGES.some((p) => bare.startsWith(p.slice(0, -"**".length)))
  );
}
