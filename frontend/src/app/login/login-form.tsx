"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useAuth, safeDestination } from "@/context/auth-context";
import { ApiError } from "@/lib/api-client";
import { AuthShell, authStyles as styles } from "@/components/auth-shell";
import { PasswordField } from "@/components/password-field";

export function LoginForm() {
  const { logoutRevision } = useAuth();
  return <LoginFormContent key={logoutRevision} />;
}

function LoginFormContent() {
  const { user, loading, login } = useAuth();
  const router = useRouter();
  const params = useSearchParams();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [emailError, setEmailError] = useState("");
  const [passwordError, setPasswordError] = useState("");
  const emailRef = useRef<HTMLInputElement>(null);
  const passwordRef = useRef<HTMLInputElement>(null);
  const errorRef = useRef<HTMLParagraphElement>(null);
  useEffect(() => { if (!loading && user) router.replace(safeDestination(params.get("next"), user.role)); }, [loading, user, router, params]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    setError(""); setEmailError(""); setPasswordError("");
    if (!email.trim()) { setEmailError("Saisissez votre adresse e-mail."); emailRef.current?.focus(); return; }
    if (!emailRef.current?.validity.valid) { setEmailError("Saisissez une adresse e-mail valide."); emailRef.current?.focus(); return; }
    if (!password) { setPasswordError("Saisissez votre mot de passe."); passwordRef.current?.focus(); return; }
    setBusy(true);
    try { await login(email.trim(), password, params.get("next")); }
    catch (err) {
      setError(err instanceof ApiError && err.code === "network_error" ? "Connexion impossible. Vérifiez votre connexion et réessayez." : "Adresse e-mail ou mot de passe incorrect. Vérifiez vos identifiants et réessayez.");
      requestAnimationFrame(() => errorRef.current?.focus());
    } finally { setBusy(false); }
  }

  return <AuthShell title="Connexion" description="Accédez à votre espace de travail ColisDex.">
    {params.get("reason") === "session-expired" && <p className={`${styles.feedback} ${styles.info}`} role="status">Votre session a expiré. Connectez-vous à nouveau pour continuer.</p>}
    {error && <p ref={errorRef} tabIndex={-1} className={`${styles.feedback} ${styles.error}`} role="alert">{error}</p>}
    <form className={styles.form} onSubmit={submit} noValidate>
      <div className={styles.field}><label htmlFor="email">Adresse e-mail</label><input ref={emailRef} id="email" name="email" type="email" autoComplete="username" inputMode="email" value={email} onChange={e => setEmail(e.target.value)} aria-invalid={Boolean(emailError)} aria-describedby={emailError ? "email-error" : undefined} />{emailError && <p id="email-error" className={styles.fieldError}>{emailError}</p>}</div>
      <PasswordField id="password" label="Mot de passe" value={password} onChange={setPassword} autoComplete="current-password" error={passwordError} inputRef={passwordRef} />
      <div className={styles.linkRow}><Link className={styles.secondaryLink} href="/forgot-password">Mot de passe oublié ?</Link></div>
      <button className={styles.primary} type="submit" disabled={busy} aria-busy={busy}>{busy ? "Connexion en cours…" : "Se connecter"}</button>
    </form>
  </AuthShell>;
}
