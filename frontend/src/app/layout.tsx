import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Inter, Space_Grotesk } from "next/font/google";
import Footer from "@/components/Footer";
import Navbar from "@/components/Navbar";
import { AuthProvider } from "@/lib/auth-context";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter", display: "swap" });
const grotesk = Space_Grotesk({ subsets: ["latin"], variable: "--font-space-grotesk", display: "swap" });

export const metadata: Metadata = {
  title: "CyberShield AI: explainable scam defense for India",
  description: "Detect Digital Arrest scams, UPI/KYC phishing, malicious APKs and deceptive URLs with transparent hybrid AI.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" data-senior="false" className={`${inter.variable} ${grotesk.variable}`}>
      <body>
        <AuthProvider>
          <Navbar />
          <main className="mx-auto max-w-7xl px-4 py-8 md:px-8">{children}</main>
          <Footer />
        </AuthProvider>
      </body>
    </html>
  );
}
