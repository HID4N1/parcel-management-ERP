"use client";
import type { PriceDecision, Quote } from "@/services/parcels.service";
import { FieldError, ParcelTextarea, useFieldAttributes } from "./validation";
import { amount, delivery } from "./shared";
import { agreedAmount, effectiveDecision, decisionFromAmount } from "@/lib/parcel-pricing";
import local from "./parcels.module.css";

export function PriceFinalization({ quote, decision, change }: { quote: Quote; decision: PriceDecision; change: (decision: PriceDecision) => void }) {
  const attributes = useFieldAttributes();
  const minimum = quote.quote.settings[quote.quote.pricing_type === "STANDARD" ? "minimum_standard_price" : "minimum_forfait_price"];
  const current = effectiveDecision(quote, decision);
  return <><div className={local.quote}><p>Prix {quote.quote.pricing_type === "STANDARD" ? "calculé" : "FORFAIT saisi"} : <strong>{amount(quote.quote.final_amount)}</strong></p><p>{delivery(quote.quote.delivery_mode)} · {quote.quote.currency}</p></div>
    <label>Prix final convenu (MAD)<input {...attributes("final_amount")} type="number" inputMode="decimal" min={minimum} step="0.01" required value={current.amount} onKeyDown={event => { if (["e", "E", "+", "-"].includes(event.key)) event.preventDefault(); }} onChange={event => change(decisionFromAmount(quote, event.target.value, decision.reason))} /><FieldError name="final_amount" /><small>Minimum {amount(minimum)}. Le tarif global n’est pas modifié.</small></label>
    {current.action === "MODIFY" && <ParcelTextarea name="adjustment_reason" label="Motif de l’ajustement obligatoire" value={decision.reason} onChange={reason => change({ ...current, reason })} />}
    <p>Prix final à enregistrer : <strong>{/^\d+(?:\.\d{1,2})?$/.test(current.amount) ? amount(agreedAmount(quote, current)) : "Montant à compléter"}</strong></p>
  </>;
}
