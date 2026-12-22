import type { Metadata } from "next";
import { Source_Serif_4, Source_Sans_3 } from "next/font/google";
import "./globals.css";
import { AuthProvider } from "@/lib/auth";
import { WhatsAppFab } from "@/components/whatsapp-button";
import { InstallAppPrompt } from "@/components/install-app-prompt";
import { EdrAssistant } from "@/components/edr-assistant";

const display = Source_Serif_4({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-display",
  display: "swap",
});
const sans = Source_Sans_3({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-sans",
  display: "swap",
});

export const metadata: Metadata = {
  title: "EDR GROUPS PVT LTD | Property decisions, made clearer",
  description: "EDR GROUPS PVT LTD helps people make clear property decisions, including residential plots and selected opportunities in Tirupati.",
  applicationName: "EDR GROUPS PVT LTD",
  generator: "EDR GROUPS PVT LTD",
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000"),
  openGraph: {
    title: "EDR GROUPS PVT LTD | Property decisions. Made clearer.",
    description: "Residential plots and carefully selected property opportunities in and around Tirupati.",
    type: "website",
    siteName: "EDR GROUPS PVT LTD",
  },
  twitter: {
    card: "summary_large_image",
    title: "EDR GROUPS PVT LTD | Property decisions. Made clearer.",
    description: "Residential plots and carefully selected property opportunities in and around Tirupati.",
  },
  icons: { icon: "/assets/branding/edr-groups-summit-logo.png", apple: "/assets/branding/edr-groups-summit-logo.png" },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${display.variable} ${sans.variable}`}>
      <body>
        <a href="#main" className="skip-link">Skip to content</a>
        <AuthProvider>
          {children}
          <WhatsAppFab />
          <EdrAssistant />
          <InstallAppPrompt />
        </AuthProvider>
      </body>
    </html>
  );
}
