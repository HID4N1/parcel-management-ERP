"use client";
import { useState } from "react";
import { useAuth } from "@/context/auth-context";

export function Dashboard({ title }: { title: string }) {
  const { user, logout } = useAuth();
  const [busy, setBusy] = useState(false);
  if (!user) return null;
  return <section className="dashboard"><h1>{title}</h1><p>{user.name}</p><p>{user.email}</p>{user.role === "AGENT" && user.agency_name && <p>Agence : {user.agency_name}</p>}<p>Votre tableau de bord est prêt.</p><button disabled={busy} onClick={async () => { setBusy(true); await logout(); }}>Se déconnecter</button></section>;
}
