"use client";
import { useAuth } from "@/context/auth-context";
import { MobileMenuButton } from "./app-shell";
import { AppBreadcrumb } from "./app-breadcrumb";

export function Dashboard({ title }: { title: string }) {
  const { user } = useAuth();
  if (!user) return null;
  return <section className="dashboard"><div className="page-heading"><MobileMenuButton /><div className="page-heading-content"><AppBreadcrumb /><h1>{title}</h1></div></div><dl className="dashboard-details"><div><dt>Nom</dt><dd>{user.name}</dd></div><div><dt>Adresse e-mail</dt><dd>{user.email}</dd></div>{user.role === "AGENT" && user.agency_name && <div><dt>Agence</dt><dd>{user.agency_name}</dd></div>}</dl></section>;
}
