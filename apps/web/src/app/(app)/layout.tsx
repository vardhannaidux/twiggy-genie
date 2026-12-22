import { AppShell } from "@/components/account/app-shell";
import { QueryProvider } from "@/components/query-provider";
import { ReplaceCartDialog } from "@/components/shop/shop-panel";
import { ShopProvider } from "@/components/shop/use-shop";
import { Toaster } from "@/components/ui/toast";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <QueryProvider>
      <ShopProvider>
        <AppShell>{children}</AppShell>
        <ReplaceCartDialog />
        <Toaster />
      </ShopProvider>
    </QueryProvider>
  );
}
