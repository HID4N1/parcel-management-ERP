"use client";

import { Suspense, useState, type FormEvent } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { apiRequest, ApiError } from "@/lib/api-client";

function ResetPasswordForm() {
  const params = useSearchParams();
  const uid = params.get("uid");
  const token = params.get("token");
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  if (!uid || !token) {
    return <main className="login-page"><div className="login-panel"><h1>Lien nécessaire</h1><p>Contactez votre administrateur pour obtenir un lien de création ou de réinitialisation de mot de passe.</p><Link href="/login">Retour à la connexion</Link></div></main>;
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setSuccess("");
    if (password !== confirmation) {
      setError("Les mots de passe ne correspondent pas.");
      return;
    }
    setBusy(true);
    try {
      await apiRequest("/auth/password-reset/confirm/", { method: "POST", body: { uid, token, password } });
      setSuccess("Mot de passe défini. Vous pouvez vous connecter.");
    } catch (err) {
      if (err instanceof ApiError && err.details && typeof err.details === "object") {
        const details = err.details as Record<string, unknown>;
        const first = details.password || details.token;
        setError(Array.isArray(first) ? String(first[0]) : first ? String(first) : err.message);
      } else {
        setError(err instanceof ApiError ? err.message : "Une erreur est survenue. Réessayez.");
      }
    } finally {
      setBusy(false);
    }
  }

  return <main className="login-page"><div className="login-panel"><p className="login-brand">Gestion des colis</p><h1>Définir le mot de passe</h1><p className="login-description">Choisissez un mot de passe pour accéder à votre compte.</p><form className="login-form" onSubmit={submit}><label htmlFor="password">Nouveau mot de passe</label><input id="password" type="password" autoComplete="new-password" required minLength={8} value={password} onChange={event => setPassword(event.target.value)} /><label htmlFor="confirm">Confirmer le mot de passe</label><input id="confirm" type="password" autoComplete="new-password" required value={confirmation} onChange={event => setConfirmation(event.target.value)} />{error && <p role="alert" className="form-error">{error}</p>}{success && <p role="status">{success}</p>}<button disabled={busy || Boolean(success)}>{busy ? "Enregistrement…" : "Définir le mot de passe"}</button><Link href="/login">Retour à la connexion</Link></form></div></main>;
}

export default function ResetPasswordPage() {
  return <Suspense fallback={<main className="login-page" role="status">Chargement…</main>}><ResetPasswordForm /></Suspense>;
}
