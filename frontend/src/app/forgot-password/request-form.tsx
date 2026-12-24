"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import Link from "next/link";
import { apiRequest } from "@/lib/api-client";
import { AuthShell, authStyles as styles } from "@/components/auth-shell";

export function ForgotPasswordForm() {
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const emailRef = useRef<HTMLInputElement>(null);
  const errorRef = useRef<HTMLParagraphElement>(null);
  useEffect(() => { if (sent) document.getElementById("auth-title")?.focus(); }, [sent]);
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    if (!email.trim() || !emailRef.current?.validity.valid) { setError("Saisissez une adresse e-mail valide."); emailRef.current?.focus(); return; }
    setError(""); setBusy(true);
    try { await apiRequest("/auth/password-reset/", { method: "POST", body: { email: email.trim() } }); setSent(true); }
    catch { setError("La demande n’a pas pu être envoyée. Réessayez dans quelques instants."); requestAnimationFrame(() => errorRef.current?.focus()); }
    finally { setBusy(false); }
  }
  if (sent) return <AuthShell title="Vérifiez votre messagerie" description="Si un compte actif correspond à cette adresse, vous recevrez un lien pour réinitialiser votre mot de passe."><div className={styles.actions}><Link className={styles.secondaryLink} href="/login">Retour à la connexion</Link></div></AuthShell>;
  return <AuthShell title="Mot de passe oublié" description="Saisissez l’adresse e-mail de votre compte pour recevoir un lien de réinitialisation.">
    {error && <p ref={errorRef} tabIndex={-1} className={`${styles.feedback} ${styles.error}`} role="alert">{error}</p>}
    <form className={styles.form} onSubmit={submit} noValidate>
      <div className={styles.field}><label htmlFor="email">Adresse e-mail</label><input ref={emailRef} id="email" name="email" type="email" autoComplete="email" inputMode="email" value={email} onChange={event => setEmail(event.target.value)} aria-invalid={Boolean(error)} aria-describedby={error ? "request-error" : undefined} />{error && <p id="request-error" className={styles.fieldError}>{error}</p>}</div>
      <button className={styles.primary} type="submit" disabled={busy} aria-busy={busy}>{busy ? "Envoi en cours…" : "Envoyer le lien"}</button>
      <Link className={styles.secondaryLink} href="/login">Retour à la connexion</Link>
    </form>
  </AuthShell>;
}
