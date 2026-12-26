"use client";
import { QuoteDetails, errorMessage } from "./shared";
import type { useParcelQuote } from "./use-parcel-quote";
import styles from "@/components/management/management.module.css";
import local from "./parcels.module.css";
export function AutomaticPrice({ calculation, showQuote = true }: { showQuote?: boolean; calculation: ReturnType<typeof useParcelQuote> }) {
  return <div aria-live="polite" aria-busy={calculation.pending}>
    {calculation.invalid && <p className={local.pricingState}>Saisissez un poids positif (3 décimales maximum) ou un montant FORFAIT valide (2 décimales maximum).</p>}
    {calculation.pending && <p className={local.pricingState} role="status">Calcul du tarif…</p>}
    {!!calculation.error && <p role="alert" className={styles.error}>{errorMessage(calculation.error)} <button type="button" onClick={calculation.retry}>Réessayer le calcul</button></p>}
    {showQuote && calculation.quote && <QuoteDetails quote={calculation.quote.quote} />}
  </div>;
}
