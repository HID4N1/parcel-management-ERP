"use client";
import { useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { useAuth, safeDestination } from "@/context/auth-context";
import { ApiError } from "@/lib/api-client";

export function LoginForm() {
  const { user, loading, login } = useAuth();
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => { if (!loading && user) router.replace(safeDestination(null, user.role)); }, [loading, user, router]);
  if (loading || user) return <main className="loading-state">Chargement…</main>;
  async function submit(event: FormEvent) {
    event.preventDefault(); setError(""); setBusy(true);
    try { await login(email.trim(), password, new URLSearchParams(window.location.search).get("next")); }
    catch (err) { setError(err instanceof ApiError ? err.message : "Connexion impossible."); setBusy(false); }
  }
  return <main className="login-page"><div className="login-panel"><p className="login-brand">Gestion des colis</p><h1>Connexion</h1><p className="login-description">Accédez à votre espace de travail.</p><form className="login-form" onSubmit={submit}><label htmlFor="email">Adresse e-mail</label><input id="email" type="email" autoComplete="email" required value={email} onChange={e => setEmail(e.target.value)} /><label htmlFor="password">Mot de passe</label><input id="password" type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)} />{error && <p role="alert" className="form-error">{error}</p>}<button disabled={busy}>{busy ? "Connexion…" : "Se connecter"}</button><p>Mot de passe oublié ? Contactez votre administrateur pour obtenir un lien de réinitialisation.</p></form></div></main>;
}
