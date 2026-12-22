import Image from "next/image";

import { foodImages } from "@/lib/food-images";
import { cn } from "@/lib/utils";

/** The biryani bowl from above, without its background. Decoration only, so screen readers skip it. */
export function Bowl({ className, sizes, eager = false }: { className?: string; sizes: string; eager?: boolean }) {
  const images = foodImages("hyderabadi-chicken-biryani");
  if (!images?.bowl) return null;
  return (
    <Image
      src={images.bowl}
      alt=""
      width={720}
      height={720}
      sizes={sizes}
      loading={eager ? "eager" : "lazy"}
      className={cn("pointer-events-none rounded-full select-none", className)}
    />
  );
}
