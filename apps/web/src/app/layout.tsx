import type { Metadata, Viewport } from "next";
import { Anek_Latin } from "next/font/google";
import localFont from "next/font/local";

import { SessionProvider } from "@/components/account/session";
import { WakeNotice } from "@/components/wake-notice";

import "./globals.css";

const anek = Anek_Latin({ variable: "--font-anek", subsets: ["latin"], axes: ["wdth"] });
// Anek Telugu (SIL Open Font License) cut down to the letters of the one phrase on the home page.
const anekTelugu = localFont({ variable: "--font-anek-telugu", src: "./anek-telugu-subset.woff2", preload: false });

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
        <WakeNotice />
      </body>
    </html>
  );
}
