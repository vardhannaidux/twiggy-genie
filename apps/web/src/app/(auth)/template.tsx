import { PageTransition } from "@/components/animations/PageTransition";

export default function AuthTemplate({ children }: { children: React.ReactNode }) {
  return <PageTransition>{children}</PageTransition>;
}
