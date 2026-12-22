import { Logo } from "@/components/logo";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="mx-auto min-h-dvh w-full max-w-xl px-4 py-5 sm:px-6">
      <Logo />
      <main className="py-10 sm:py-14">{children}</main>
    </div>
  );
}
