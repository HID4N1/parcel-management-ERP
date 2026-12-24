"use client";
import { useState, type Ref } from "react";
import { authStyles as styles } from "./auth-shell";

export function PasswordField({ id, label, value, onChange, autoComplete, error, help, inputRef }: {
  id: string; label: string; value: string; onChange: (value: string) => void; autoComplete: "current-password" | "new-password";
  error?: string; help?: string; inputRef?: Ref<HTMLInputElement>;
}) {
  const [visible, setVisible] = useState(false);
  const describedBy = [help && `${id}-help`, error && `${id}-error`].filter(Boolean).join(" ") || undefined;
  return <div className={styles.field}>
    <label htmlFor={id}>{label}</label>
    <div className={styles.passwordWrap}>
      <input ref={inputRef} id={id} name={id} type={visible ? "text" : "password"} autoComplete={autoComplete} value={value} onChange={event => onChange(event.target.value)} aria-invalid={Boolean(error)} aria-describedby={describedBy} />
      <button type="button" className={styles.visibility} onClick={() => setVisible(!visible)} aria-label={`${visible ? "Masquer" : "Afficher"} ${label.toLowerCase()}`} aria-pressed={visible}>{visible ? "Masquer" : "Afficher"}</button>
    </div>
    {help && <p id={`${id}-help`} className={styles.help}>{help}</p>}
    {error && <p id={`${id}-error`} className={styles.fieldError}>{error}</p>}
  </div>;
}
