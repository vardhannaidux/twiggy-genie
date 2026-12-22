import { PageTransition } from "@/components/animations/PageTransition";

export default function AppTemplate({ children }: { children: React.ReactNode }) {
  return <PageTransition className="flex min-h-0 flex-1 flex-col">{children}</PageTransition>;
}
