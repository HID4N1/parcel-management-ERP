"use client";

import { Popup } from "@/components/ui/popup";
import { useEffect, useState, type FormEvent } from "react";
import { ApiError } from "@/lib/api-client";
import { MobileMenuButton } from "@/components/layout/app-shell";
import { PricingPreview } from "./pricing-preview";
import { sameDecimal, scaledDecimal } from "./decimal-input";
import { pricingService, type PricingConfiguration, type PricingValues } from "@/services/pricing.service";
import styles from "./pricing.module.css";

type Setting = { key: keyof PricingValues; label: string; help: string; unit: string; min: string; sliderMin: string; sliderMax: string; sliderStep: string; inputStep: string; places: number };
const fields: Setting[] = [
  { key: "pickup_rate", label: "Retrait en agence", help: "Tarif par kilogramme pour un retrait en agence.", unit: "MAD/kg", min: "0.01", sliderMin: "1", sliderMax: "50", sliderStep: "1", inputStep: "0.01", places: 2 },
  { key: "home_delivery_rate", label: "Livraison à domicile", help: "Remplace le tarif de retrait ; il ne s’y ajoute pas.", unit: "MAD/kg", min: "0.01", sliderMin: "1", sliderMax: "50", sliderStep: "1", inputStep: "0.01", places: 2 },
  { key: "weight_tolerance", label: "Tolérance d’arrondi", help: "Fraction de kg arrondie vers le bas, limite comprise.", unit: "kg", min: "0", sliderMin: "0", sliderMax: "0.999", sliderStep: "0.01", inputStep: "0.001", places: 3 },
  { key: "minimum_billable_weight", label: "Poids minimum facturable", help: "Poids plancher appliqué après l’arrondi.", unit: "kg", min: "0.001", sliderMin: "1", sliderMax: "30", sliderStep: "1", inputStep: "0.001", places: 3 },
  { key: "minimum_standard_price", label: "Prix minimum STANDARD", help: "Montant plancher après application du tarif au poids facturable.", unit: "MAD", min: "0.01", sliderMin: "1", sliderMax: "400", sliderStep: "1", inputStep: "0.01", places: 2 },
  { key: "minimum_forfait_price", label: "Prix minimum FORFAIT", help: "Montant final saisi par l’agent, livraison comprise le cas échéant.", unit: "MAD", min: "0.01", sliderMin: "1", sliderMax: "400", sliderStep: "1", inputStep: "0.01", places: 2 },
];
function valuesOf(data: PricingConfiguration): PricingValues { return Object.fromEntries(fields.map(field => [field.key, data[field.key]])) as PricingValues; }
function errorsOf(cause: ApiError): Record<string, string> {
  if (!cause.details || typeof cause.details !== "object") return {};
  return Object.fromEntries(Object.entries(cause.details).map(([key, value]) => [key, Array.isArray(value) ? String(value[0]) : String(value)]));
}

export function PricingSettings() {
  const [configuration, setConfiguration] = useState<PricingConfiguration | null>(null);
  const [values, setValues] = useState<PricingValues | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [stale, setStale] = useState(false);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  async function load() {
    setLoading(true); setError(""); setStale(false);
    try { const data = await pricingService.get(); setConfiguration(data); setValues(valuesOf(data)); setFieldErrors({}); setSuccess(""); }
    catch (cause) { setError(cause instanceof ApiError ? cause.message : "Impossible de charger les paramètres."); }
    finally { setLoading(false); }
  }
  useEffect(() => {
    let active = true;
    pricingService.get().then(data => {
      if (active) { setConfiguration(data); setValues(valuesOf(data)); setLoading(false); }
    }).catch(cause => {
      if (active) { setError(cause instanceof ApiError ? cause.message : "Impossible de charger les paramètres."); setLoading(false); }
    });
    return () => { active = false; };
  }, []);
  const dirty = Boolean(configuration && values && fields.some(field => !sameDecimal(values[field.key], configuration[field.key], field.places)));
  useEffect(() => {
    if (!dirty) return;
    const warn = (event: BeforeUnloadEvent) => { event.preventDefault(); };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);
  function change(key: keyof PricingValues, value: string) {
    setValues(current => current ? { ...current, [key]: value } : current);
    setFieldErrors(current => { const next = { ...current }; delete next[key]; return next; });
    setSuccess("");
  }
  function cancel() {
    if (!configuration) return;
    setValues(valuesOf(configuration)); setFieldErrors({}); setError(""); setSuccess("");
  }
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!configuration || !values) return;
    setBusy(true); setError(""); setSuccess(""); setFieldErrors({});
    try { const updated = await pricingService.update(values, configuration.revision); setConfiguration(updated); setValues(valuesOf(updated)); setSuccess("Modifications enregistrées."); setStale(false); }
    catch (cause) {
      if (cause instanceof ApiError && cause.status === 409) { setStale(true); setError("Un autre administrateur a modifié la tarification. Rechargez les paramètres pour voir la version actuelle."); }
      else { setError(cause instanceof ApiError ? cause.message : "L’enregistrement a échoué."); if (cause instanceof ApiError) setFieldErrors(errorsOf(cause)); }
    } finally { setBusy(false); }
  }
  return <div className={styles.page}>
    <header className={styles.heading}><MobileMenuButton /><div><h1>Tarification</h1><p>Paramètres communs à tous les trajets, en dirhams marocains.</p></div></header>
    <div className={styles.workspace}>
      <div className={styles.configuration}>
        {loading && <p className={styles.feedback} role="status">Chargement des paramètres…</p>}
        {error && <Popup tone="error" onClose={() => setError("")}>{error}</Popup>}
        {stale && <div className={styles.actions}><button type="button" onClick={() => void load()}>Recharger les paramètres actuels</button></div>}
        {!loading && !configuration && <div className={styles.actions}><button type="button" onClick={() => void load()}>Réessayer</button></div>}
        {configuration && values && <form className={styles.settingsForm} onSubmit={save}>
          <SettingsGroup title="Tarifs STANDARD" help="Un seul tarif est appliqué selon le mode de livraison." fields={fields.slice(0, 2)} values={values} errors={fieldErrors} onChange={change} />
          <SettingsGroup title="Règles de poids" help="Le poids facturable est calculé après l’arrondi." fields={fields.slice(2, 4)} values={values} errors={fieldErrors} onChange={change} />
          <SettingsGroup title="Prix minimums" help="Les minimums STANDARD et FORFAIT se règlent séparément." fields={fields.slice(4)} values={values} errors={fieldErrors} onChange={change} />
          <p className={styles.meta}>{configuration.updated_at ? `Dernière modification : ${configuration.updated_by?.name ?? "Administrateur"}, le ${new Intl.DateTimeFormat("fr-MA", { dateStyle: "medium", timeStyle: "short" }).format(new Date(configuration.updated_at))}` : "Paramètres initiaux · aucune modification enregistrée"} · Révision {configuration.revision}</p>
          <div className={styles.saveBar}><span className={styles.meta}>{dirty ? "Modifications non enregistrées" : "Aucune modification"}</span><div className={styles.actions}><button type="button" onClick={cancel} disabled={!dirty || busy}>Annuler les modifications</button><button className={styles.primary} type="submit" disabled={!dirty || busy || stale}>{busy ? "Enregistrement…" : "Enregistrer les modifications"}</button></div></div>
          {success && <Popup tone="success" onClose={() => setSuccess("")}>{success}</Popup>}
        </form>}
      </div>
      <aside className={styles.simulation}><PricingPreview draftSettings={dirty ? values : undefined} draftReady={Boolean(configuration && values)} configurationRevision={configuration?.revision} onDraftErrors={setFieldErrors} /></aside>
    </div>
  </div>;
}

function SettingsGroup({ title, help, fields: group, values, errors, onChange }: { title: string; help: string; fields: Setting[]; values: PricingValues; errors: Record<string, string>; onChange: (key: keyof PricingValues, value: string) => void }) {
  return <section className={styles.section}><div><h2>{title}</h2><p>{help}</p></div><div className={styles.settingsGrid}>{group.map(field => <SettingField key={field.key} field={field} value={values[field.key]} error={errors[field.key]} onChange={value => onChange(field.key, value)} />)}</div></section>;
}

function SettingField({ field, value, error, onChange }: { field: Setting; value: string; error?: string; onChange: (value: string) => void }) {
  const parsed = scaledDecimal(value, field.places);
  const minimum = scaledDecimal(field.sliderMin, field.places)!;
  const convenienceMax = scaledDecimal(field.sliderMax, field.places)!;
  const valid = parsed !== null && parsed >= minimum && (field.key !== "weight_tolerance" || parsed <= convenienceMax);
  const scale = BigInt(10) ** BigInt(field.places);
  const sliderMax = valid && parsed !== null && parsed > convenienceMax
    ? field.sliderStep === "1" ? String((parsed + scale - BigInt(1)) / scale) : value
    : field.sliderMax;
  const sliderValue = valid && parsed !== null
    ? field.sliderStep === "1" ? String(parsed / scale) : value
    : field.sliderMin;
  const id = `setting-${field.key}`;
  const helpId = `${id}-help`, errorId = `${id}-error`;
  return <div className={styles.setting}>
    <div className={styles.settingHead}><label htmlFor={`${id}-number`}>{field.label}</label><output htmlFor={`${id}-number ${id}-slider`}>{value || "—"} {field.unit}</output></div>
    <p id={helpId}>{field.help}</p>
    <div className={styles.settingControls}>
      <input id={`${id}-slider`} type="range" min={field.sliderMin} max={sliderMax} step={field.sliderStep} value={sliderValue} aria-label={`${field.label} (${field.unit})`} aria-valuetext={`${sliderValue} ${field.unit}`} aria-describedby={helpId} onChange={event => onChange(event.target.value)} />
      <div className={styles.numberWrap}><input id={`${id}-number`} type="number" inputMode="decimal" required min={field.min} max={field.key === "weight_tolerance" ? "0.999" : undefined} step={field.inputStep} value={value} aria-label={`${field.label} (${field.unit})`} aria-invalid={Boolean(error)} aria-describedby={`${helpId}${error ? ` ${errorId}` : ""}`} onChange={event => onChange(event.target.value)} /><span aria-hidden="true">{field.unit}</span></div>
    </div>
    <small>Curseur : {field.sliderMin}–{field.sliderMax} {field.unit}, par pas de {field.sliderStep}. Saisie précise possible hors de cette plage.</small>
    {error && <small id={errorId} className={styles.fieldError}>{error}</small>}
  </div>;
}
