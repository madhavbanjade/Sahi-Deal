import Image from "next/image";

import { isStoreImage } from "@/lib/image-hosts";
import { cn } from "@/lib/utils";

const TINTS = ["bg-tint-1", "bg-tint-2", "bg-tint-3", "bg-tint-4"];

/**
 * A square product photo on a soft tint (the boards' "Product photo" slot). Store photos are
 * served as WebP by next/image; a product without one, or with one from an unlisted host, shows
 * the camera tile.
 */
export function ProductShot({
  src,
  alt,
  index = 0,
  sizes,
  className,
  priority = false,
}: {
  src: string | null;
  alt: string;
  index?: number;
  sizes: string;
  className?: string;
  priority?: boolean;
}) {
  return (
    <span
      className={cn(
        "shot relative grid aspect-square place-items-center overflow-hidden rounded-[10px]",
        TINTS[index % TINTS.length],
        className,
      )}
    >
      {src && isStoreImage(src) ? (
        <Image
          src={src}
          alt={alt}
          fill
          sizes={sizes}
          priority={priority}
          className="object-contain p-3 mix-blend-multiply"
        />
      ) : (
        <span className="inline-flex items-center gap-1.5 rounded-full bg-surface/75 px-2.5 py-1.5 text-xs font-medium text-warm-muted">
          <svg width="14" height="14" viewBox="0 0 24 24" aria-hidden="true">
            <path
              d="M4 7h3l2-3h6l2 3h3v13H4z M12 10a3.5 3.5 0 1 1 0 7 3.5 3.5 0 0 1 0-7z"
              fill="none"
              stroke="currentColor"
              strokeWidth={1.8}
              strokeLinejoin="round"
            />
          </svg>
          No photo
        </span>
      )}
    </span>
  );
}
