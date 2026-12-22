import type { Metadata, Viewport } from "next";
import { Anek_Latin, Anek_Telugu } from "next/font/google";

import { SessionProvider } from "@/components/account/session";

import "./globals.css";

const anek = Anek_Latin({ variable: "--font-anek", subsets: ["latin"], axes: ["wdth"] });
// One decorative word on the home page, so it is not preloaded.
const anekTelugu = Anek_Telugu({ variable: "--font-anek-telugu", subsets: ["telugu"], preload: false });

export const metadata: Metadata = {
  title: { default: "Twiggy Genie: say what you're hungry for", template: "%s | Twiggy Genie" },
  description:
    "Tell Genie what you feel like eating. It finds a real dish that fits your diet, allergies and budget, and orders only when you say yes.",
};
export const viewport: Viewport = { themeColor: "#121316", interactiveWidget: "resizes-content" };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`dark ${anek.variable} ${anekTelugu.variable} antialiased`}>
      <body>
        <SessionProvider>{children}</SessionProvider>
      </body>
    </html>
  );
}
