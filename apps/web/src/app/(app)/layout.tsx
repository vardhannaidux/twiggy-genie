import { AppShell } from "@/components/account/app-shell";
import { ReplaceCartDialog } from "@/components/shop/shop-panel";
import { ShopProvider } from "@/components/shop/use-shop";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <ShopProvider>
      <AppShell>{children}</AppShell>
      <ReplaceCartDialog />
    </ShopProvider>
  );
}
