"use client";

import { Popup } from "@/components/ui/popup";
import { Suspense, useEffect, useRef, useState, type FormEvent } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { apiRequest, ApiError } from "@/lib/api-client";
import { useAuth } from "@/context/auth-context";
import { AuthShell, authStyles as styles } from "@/components/auth-shell";
import { PasswordField } from "@/components/password-field";

function ResetPasswordForm() {
  const { clearSession } = useAuth();
  const params = useSearchParams();
  const uid = params.get("uid");
  const token = params.get("token");
  const [state, setState] = useState<"checking" | "valid" | "invalid" | "success" | "unavailable">("checking");
  const [initialSetup, setInitialSetup] = useState(false);
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [passwordError, setPasswordError] = useState("");
  const [confirmationError, setConfirmationError] = useState("");
  const [generalError, setGeneralError] = useState("");
  const [busy, setBusy] = useState(false);
  const passwordRef = useRef<HTMLInputElement>(null);
  const confirmationRef = useRef<HTMLInputElement>(null);
  const generalRef = useRef<HTMLParagraphElement>(null);

  useEffect(() => {
    if (!uid || !token) return;
    let active = true;
    apiRequest<{ initial_setup: boolean }>("/auth/password-reset/check/", { method: "POST", body: { uid, token } })
      .then(data => { if (active) { setInitialSetup(data.initial_setup); setState("valid"); } })
      .catch(error => { if (active) setState(error instanceof ApiError && error.status === 400 ? "invalid" : "unavailable"); });
    return () => { active = false; };
  }, [uid, token]);

  useEffect(() => {
    const title = state === "success" ? "Mot de passe mis à jour" : !uid || !token || state === "invalid" ? "Lien invalide ou expiré" : state === "unavailable" ? "Lien indisponible" : state === "checking" ? "Vérification du lien" : initialSetup ? "Définir votre mot de passe" : "Réinitialiser votre mot de passe";
    document.title = `${title} | ColisDex`;
  }, [uid, token, state, initialSetup]);

  useEffect(() => { if (state === "invalid" || state === "success") document.getElementById("auth-title")?.focus(); }, [state]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    setPasswordError(""); setConfirmationError(""); setGeneralError("");
    if (!password) { setPasswordError("Saisissez un nouveau mot de passe."); passwordRef.current?.focus(); return; }
    if (!confirmation) { setConfirmationError("Confirmez votre mot de passe."); confirmationRef.current?.focus(); return; }
    if (password !== confirmation) { setConfirmationError("Les mots de passe ne correspondent pas."); confirmationRef.current?.focus(); return; }
    setBusy(true);
    try {
      await apiRequest("/auth/password-reset/confirm/", { method: "POST", body: { uid, token, password } });
      clearSession(); setPassword(""); setConfirmation("");
      window.history.replaceState(null, "", "/reset-password");
      setState("success");
    } catch (error) {
      if (error instanceof ApiError && error.status === 400 && error.details && typeof error.details === "object") {
        const details = error.details as Record<string, unknown>;
        if (details.token) { setPassword(""); setConfirmation(""); setState("invalid"); return; }
        if (details.password) { const messages = details.password; setPasswordError(Array.isArray(messages) ? messages.map(String).join(" ") : String(messages)); passwordRef.current?.focus(); return; }
      }
      setGeneralError("Le mot de passe n’a pas pu être enregistré. Réessayez.");
      requestAnimationFrame(() => generalRef.current?.focus());
    } finally { setBusy(false); }
  }

  if (state === "success") return <AuthShell title="Mot de passe mis à jour" description="Votre mot de passe a été enregistré. Connectez-vous avec votre nouveau mot de passe."><div className={styles.actions}><Link className={`${styles.primary} ${styles.primaryLink}`} href="/login">Se connecter</Link></div></AuthShell>;
  if (!uid || !token || state === "invalid") return <AuthShell title="Lien invalide ou expiré" description="Ce lien n’est plus utilisable. Il peut avoir expiré ou avoir déjà été utilisé."><div className={styles.actions}><Link className={`${styles.primary} ${styles.primaryLink}`} href="/forgot-password">Demander un nouveau lien</Link><Link className={styles.secondaryLink} href="/login">Retour à la connexion</Link></div></AuthShell>;
  if (state === "checking") return <AuthShell title="Vérification du lien" description="Vérification de votre lien de réinitialisation…" />;
  if (state === "unavailable") return <AuthShell title="Lien indisponible" description="Nous n’avons pas pu vérifier votre lien pour le moment. Réessayez dans quelques instants."><div className={styles.actions}><Link className={styles.secondaryLink} href="/forgot-password">Demander un nouveau lien</Link></div></AuthShell>;
  return <AuthShell title={initialSetup ? "Définir votre mot de passe" : "Réinitialiser votre mot de passe"} description="Choisissez un nouveau mot de passe pour accéder à ColisDex.">
    {generalError && <Popup tone="error" onClose={() => setGeneralError("")} messageRef={generalRef}>{generalError}</Popup>}
    <form className={styles.form} onSubmit={submit} noValidate>
      <PasswordField id="new-password" label="Nouveau mot de passe" value={password} onChange={setPassword} autoComplete="new-password" error={passwordError} help="Au moins 8 caractères. Évitez les mots de passe courants, entièrement numériques ou proches de vos informations personnelles." inputRef={passwordRef} />
      <PasswordField id="confirm-password" label="Confirmer le mot de passe" value={confirmation} onChange={setConfirmation} autoComplete="new-password" error={confirmationError} inputRef={confirmationRef} />
      <button className={styles.primary} type="submit" disabled={busy} aria-busy={busy}>{busy ? "Enregistrement en cours…" : initialSetup ? "Définir le mot de passe" : "Enregistrer le mot de passe"}</button>
      <Link className={styles.secondaryLink} href="/login">Retour à la connexion</Link>
    </form>
  </AuthShell>;
}

export default function ResetPasswordPage() {
  return <Suspense fallback={<AuthShell title="Vérification du lien" description="Vérification de votre lien de réinitialisation…" />}><ResetPasswordForm /></Suspense>;
}
