import type { PreviewInput } from "../services/pricing.service";
import type { PriceDecision, Quote } from "../services/parcels.service";

/** Validate input shape only. All rates, weights and totals are calculated by the API. */
export function pricingInputKey(input: PreviewInput): string {
  const value = input.pricing_type === "STANDARD" ? input.actual_weight : input.manual_amount;
  const pattern = input.pricing_type === "STANDARD" ? /^\d{1,7}(?:\.\d{1,3})?$/ : /^\d{1,8}(?:\.\d{1,2})?$/;
  if (!value || !pattern.test(value) || Number(value) <= 0) return "";
  return JSON.stringify({ pricing_type: input.pricing_type, delivery_mode: input.delivery_mode,
    ...(input.pricing_type === "STANDARD" ? { actual_weight: value } : { manual_amount: value }) });
}
export function agreedAmount(quote: Quote, decision: PriceDecision): string {
  return decision.action === "MODIFY" ? decision.amount : quote.quote.final_amount;
}
export function validDecision(quote: Quote | null, decision: PriceDecision): boolean {
  if (!quote || !decision.action) return false;
  if (decision.action === "CONFIRM") return true;
  if (!decision.reason.trim() || !/^\d{1,16}(?:\.\d{1,2})?$/.test(decision.amount)) return false;
  const minimum = quote.quote.settings[quote.quote.pricing_type === "STANDARD" ? "minimum_standard_price" : "minimum_forfait_price"];
  return Number(decision.amount) >= Number(minimum);
}
export function decisionPayload(decision: PriceDecision) {
  return { price_action: decision.action as "CONFIRM" | "MODIFY", ...(decision.action === "MODIFY" ? { final_amount: decision.amount, adjustment_reason: decision.reason } : {}) };
}


function moneyUnits(value: string): bigint | null {
  if (!/^\d{1,16}(?:\.\d{1,2})?$/.test(value)) return null;
  const [whole, fraction = ""] = value.split(".");
  return BigInt(whole) * BigInt(100) + BigInt(fraction.padEnd(2, "0"));
}
export function decisionFromAmount(quote: Quote, amount: string, reason: string): PriceDecision {
  const action = moneyUnits(amount) !== null && moneyUnits(amount) === moneyUnits(quote.quote.final_amount) ? "CONFIRM" : "MODIFY";
  return { action, amount, reason };
}
export function effectiveDecision(quote: Quote, decision: PriceDecision): PriceDecision {
  return decisionFromAmount(quote, decision.action ? decision.amount : quote.quote.final_amount, decision.reason);
}
