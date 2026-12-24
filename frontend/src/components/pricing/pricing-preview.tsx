"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "@/lib/api-client";
import { pricingService, type Preview, type PreviewInput, type PricingValues } from "@/services/pricing.service";
import { sameDecimal } from "./decimal-input";
import styles from "./pricing.module.css";

const amount = (value: string) => `${new Intl.NumberFormat("fr-MA", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(Number(value))} MAD`;
const weight = (value: string) => `${new Intl.NumberFormat("fr-MA", { maximumFractionDigits: 3 }).format(Number(value))} kg`;
function errorMessage(cause: unknown): string {
  if (!(cause instanceof ApiError)) return "Le calcul a échoué. Réessayez.";
  const details = cause.details && typeof cause.details === "object"
    ? Object.values(cause.details).flatMap(value => Array.isArray(value) ? value.map(String) : [String(value)]).join(" ") : "";
  const message = cause.status === 400 ? "Paramètres de simulation invalides." : cause.message;
  return `${message}${details ? ` ${details}` : ""}`;
}

export function PricingPreview({ draftSettings, draftReady = true, configurationRevision, onDraftErrors }: {
  draftSettings?: PricingValues | null; draftReady?: boolean; configurationRevision?: number;
  onDraftErrors?: (errors: Record<string, string>) => void;
} = {}) {
  const [deliveryMode, setDeliveryMode] = useState<PreviewInput["delivery_mode"]>("PICKUP");
  const [actualWeight, setActualWeight] = useState("");
  const [result, setResult] = useState<Preview | null>(null);
  const [resultKey, setResultKey] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const requestId = useRef(0);
  const controller = useRef<AbortController | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const input: PreviewInput = { pricing_type: "STANDARD", delivery_mode: deliveryMode, actual_weight: actualWeight };
  if (draftSettings) input.draft_configuration = draftSettings;
  const key = JSON.stringify({ input, configurationRevision });
  const hasValue = actualWeight !== "";
  const calculate = useCallback(async (payload: PreviewInput, fingerprint: string) => {
    if (timer.current) clearTimeout(timer.current);
    controller.current?.abort();
    const id = ++requestId.current;
    const abort = new AbortController();
    controller.current = abort;
    setBusy(true); setError("");
    try {
      const data = await pricingService.preview(payload, abort.signal);
      if (id === requestId.current) { setResult(data); setResultKey(fingerprint); onDraftErrors?.({}); }
    } catch (cause) {
      if (id === requestId.current) {
        setError(errorMessage(cause));
        if (payload.draft_configuration && cause instanceof ApiError && cause.details && typeof cause.details === "object") {
          onDraftErrors?.(Object.fromEntries(Object.entries(cause.details).map(([field, value]) => [field, Array.isArray(value) ? String(value[0]) : String(value)])));
        }
      }
    } finally { if (id === requestId.current) setBusy(false); }
  }, [onDraftErrors]);
  useEffect(() => {
    if (!draftReady || !hasValue) return;
    timer.current = setTimeout(() => { void calculate(input, key); }, 400);
    return () => { if (timer.current) clearTimeout(timer.current); controller.current?.abort(); requestId.current += 1; };
    // The serialized key captures all preview and draft values without depending on an object rebuilt during render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, draftReady, hasValue, calculate]);
  const updating = busy || Boolean(result && resultKey !== key && !error && hasValue && draftReady);
  return <section className={styles.preview} aria-labelledby="preview-title">
    <div className={styles.previewHead}><h2 id="preview-title">Simulation tarifaire</h2><p>Estimation avant enregistrement du colis.</p></div>
    <div className={styles.previewForm}>
      <fieldset className={styles.choiceGroup}><legend>Mode de livraison</legend><div className={styles.choiceButtons}>
        <button type="button" aria-pressed={deliveryMode === "PICKUP"} onClick={() => { setDeliveryMode("PICKUP"); setError(""); setBusy(false); }}>Retrait en agence</button>
        <button type="button" aria-pressed={deliveryMode === "HOME_DELIVERY"} onClick={() => { setDeliveryMode("HOME_DELIVERY"); setError(""); setBusy(false); }}>Livraison à domicile</button>
      </div></fieldset>
      <label className={styles.field}>Poids réel (kg)<input type="number" inputMode="decimal" min="0.001" step="0.001" required value={actualWeight} onChange={event => { setActualWeight(event.target.value); setError(""); setBusy(false); }} /></label>
    </div>
    <div className={styles.previewStatus} aria-live="polite">
      {!draftReady && <p className={styles.feedback}>Chargement de la configuration…</p>}
      {draftReady && !result && !error && !busy && !hasValue && <p className={styles.empty}>Saisissez un poids pour voir une estimation.</p>}
      {draftReady && busy && !result && <p className={styles.feedback}>Calcul en cours…</p>}
      {error && <p className={`${styles.feedback} ${styles.error}`} role="alert">{error}</p>}
      {result && <div className={styles.result} aria-busy={updating}>
        <div className={styles.resultHead}><h3>{result.draft_applied ? "Simulation avec modifications non enregistrées" : "Estimation avec paramètres enregistrés"}</h3>{updating && <span>Actualisation…</span>}</div>
        {resultKey !== key && <p className={styles.meta}>{error ? "Résultat précédent. Corrigez la saisie pour l’actualiser." : "Résultat précédent. Actualisation automatique en cours."}</p>}
        <dl>
          <div><dt>Tarif et livraison</dt><dd>{result.pricing_type} · {result.delivery_mode === "PICKUP" ? "Retrait en agence" : "Livraison à domicile"}</dd></div>
          {result.pricing_type === "STANDARD" && <><div><dt>Poids réel</dt><dd>{weight(result.actual_weight!)}</dd></div><div><dt>Poids arrondi</dt><dd>{weight(result.rounded_weight!)}</dd></div><div><dt>Poids facturable</dt><dd>{weight(result.billable_weight!)}</dd></div><div><dt>Tarif appliqué</dt><dd>{amount(result.applied_rate!)} / kg</dd></div></>}
          <div><dt>Minimum {result.pricing_type}</dt><dd>{amount(result.applied_minimum)}{result.minimum_applied ? " · appliqué" : ""}</dd></div>
          <div className={styles.total}><dt>Montant estimé</dt><dd>{amount(result.final_amount)}</dd></div>
        </dl>
        {result.pricing_type === "STANDARD" && !sameDecimal(result.billable_weight!, result.rounded_weight!, 3) && <p className={styles.explanation}>Le poids minimum facturable a été appliqué.</p>}
        {result.minimum_applied && <p className={styles.explanation}>Le prix minimum STANDARD a été appliqué.</p>}
        <p className={styles.meta}>Configuration : révision {result.configuration_revision}</p>
      </div>}
    </div>
  </section>;
}
