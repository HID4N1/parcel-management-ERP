import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";
import { AuthProvider } from "@/context/auth-context";

export const metadata: Metadata = {
  title: "Gestion des colis",
  description: "Espace de gestion des colis et des trajets",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="fr"><body><AuthProvider>{children}</AuthProvider></body></html>;
}
