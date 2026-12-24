"use client";
import { useAuth } from "@/context/auth-context";
import { MobileMenuButton } from "./app-shell";

export function Dashboard({ title }: { title: string }) {
  const { user } = useAuth();
  if (!user) return null;
  return <section className="dashboard"><div className="page-heading"><MobileMenuButton /><h1>{title}</h1></div><p>{user.name}</p><p>{user.email}</p>{user.role === "AGENT" && user.agency_name && <p>Agence : {user.agency_name}</p>}<p>Votre tableau de bord est prêt.</p></section>;
}
