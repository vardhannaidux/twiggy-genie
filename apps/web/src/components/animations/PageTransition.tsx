import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

/** A short rise between pages. CSS only, so the chat stays light. Used by the template.tsx files. */
export function PageTransition({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cn("page-in", className)}>{children}</div>;
}
