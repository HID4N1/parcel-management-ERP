import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";
import { AuthProvider } from "@/context/auth-context";
import { Geist } from "next/font/google";

const geist = Geist({ subsets: ["latin"], display: "swap" });

export const metadata: Metadata = {
  title: "ColisDex",
  description: "Espace de gestion des colis et des trajets",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="fr"><body className={geist.className}><AuthProvider>{children}</AuthProvider></body></html>;
}
