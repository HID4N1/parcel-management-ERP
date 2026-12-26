"use client";
import { createContext, useContext, useId, type ReactNode } from "react";
import { ApiError } from "@/lib/api-client";
import styles from "@/components/management/management.module.css";
const ValidationContext = createContext({ errors: {} as Record<string, string>, prefix: "parcel" });
export function validationErrors(error: unknown): Record<string, string> {
  if (!(error instanceof ApiError) || !error.details || typeof error.details !== "object" || error.code === "quote_changed") return {};
  return Object.fromEntries(Object.entries(error.details).map(([key, value]) => [key, Array.isArray(value) ? value.join(" ") : String(value)]));
}
export function ValidationProvider({ errors, children }: { errors: Record<string, string>; children: ReactNode }) {
  const prefix = useId();
  return <ValidationContext.Provider value={{ errors, prefix }}>{children}</ValidationContext.Provider>;
}
export function useFieldAttributes() {
  const { errors, prefix } = useContext(ValidationContext);
  return (name: string) => ({ "aria-invalid": !!errors[name], "aria-describedby": errors[name] ? `${prefix}-${name}` : undefined });
}
export function FieldError({ name }: { name: string }) {
  const { errors, prefix } = useContext(ValidationContext);
  return errors[name] ? <span className={styles.error} id={`${prefix}-${name}`}>{errors[name]}</span> : null;
}

export function ParcelTextarea({ name, label, value, onChange }: { name: string; label: string; value: string; onChange: (value: string) => void }) {
  const attributes = useFieldAttributes();
  return <label>{label}<textarea {...attributes(name)} value={value} required maxLength={1000} onChange={event => onChange(event.target.value)} /><FieldError name={name} /></label>;
}
