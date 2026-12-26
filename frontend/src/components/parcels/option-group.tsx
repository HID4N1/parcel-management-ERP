"use client";
import { useId } from "react";
import local from "./parcels.module.css";

export function OptionGroup({ label, value, onChange, options, disabled = false, required = false }: { label: string; value: string; onChange: (value: string) => void; options: { value: string; label: string; description?: string; disabled?: boolean; tone?: "danger" | "success" }[]; disabled?: boolean; required?: boolean }) {
  const name = useId();
  return <fieldset className={local.choices} disabled={disabled}><legend>{label}</legend><div className={local.choiceGrid}>{options.map(option => <label className={local.choice} key={option.value} data-selected={value === option.value} data-disabled={!!option.disabled} data-tone={option.tone}><input type="radio" name={name} value={option.value} aria-label={option.label} aria-describedby={option.description ? `${name}-${option.value}-help` : undefined} checked={value === option.value} onChange={() => onChange(option.value)} disabled={option.disabled} required={required} /><span>{option.label}</span>{option.description && <small id={`${name}-${option.value}-help`}>{option.description}</small>}</label>)}</div></fieldset>;
}
