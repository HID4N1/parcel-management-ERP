import type { Metadata } from "next";
import { Suspense } from "react";
import { LoginForm } from "./login-form";
import { AuthShell } from "@/components/auth-shell";

export const metadata: Metadata = { title: "Connexion | ColisDex" };
export default function LoginPage() {
  return <Suspense fallback={<AuthShell title="Connexion" description="Chargement de votre espace ColisDex." />}><LoginForm /></Suspense>;
}
