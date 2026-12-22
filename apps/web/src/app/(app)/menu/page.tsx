import type { Metadata } from "next";

import { Browse } from "@/components/shop/browse";
import { ShopBar, ShopPanel } from "@/components/shop/shop-panel";

export const metadata: Metadata = { title: "Menu" };

export default function MenuPage() {
  return (
    <>
      <div className="flex min-h-0 flex-1">
        <Browse />
        <ShopPanel />
      </div>
      <ShopBar />
    </>
  );
}
