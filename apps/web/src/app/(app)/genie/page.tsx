import type { Metadata } from "next";

import { Chat } from "@/components/genie/chat";
import { ShopBar, ShopPanel } from "@/components/shop/shop-panel";

export const metadata: Metadata = { title: "Chat" };

export default function GeniePage() {
  return (
    <>
      <div className="flex min-h-0 flex-1">
        <Chat />
        <ShopPanel />
      </div>
      <ShopBar />
    </>
  );
}
