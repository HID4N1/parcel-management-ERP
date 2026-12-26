type Values = Record<string, unknown>;
export type HistoryEvent = { kind: string; before: Values; after: Values };
export type HistoryLine = { label: string; before?: string; after: string };

const text = (value: unknown) => typeof value === "string" || typeof value === "number" ? String(value) : "";
const object = (value: unknown): Values => value && typeof value === "object" ? value as Values : {};
const person = (value: unknown) => { const client = object(value); return [client.first_name, client.last_name, client.phone].map(text).filter(Boolean).join(" "); };
const agency = (value: unknown) => text(object(value).name);
const weight = (value: unknown) => text(value) ? `${Number(value).toLocaleString("fr-FR", { maximumFractionDigits: 3 })} kg` : "";
const deliveryMode = (value: unknown) => value === "HOME_DELIVERY" ? "Livraison à domicile" : value === "PICKUP" ? "Retrait en agence" : "";

/** Describes a stored parcel event in words: only what changed, never raw data. */
export function historyLines(event: HistoryEvent, money: (amount: string, currency?: string) => string): HistoryLine[] {
  const before = object(event.before), after = object(event.after);
  const price = (value: unknown, currency?: unknown) => /^\d+(\.\d+)?$/.test(text(value)) ? money(text(value), text(currency) || undefined) : "";
  if (event.kind === "UPDATED") {
    const fields: [string, string, (value: unknown) => string][] = [
      ["sender_snapshot", "Expéditeur", person], ["recipient_snapshot", "Destinataire", person], ["destination_snapshot", "Destination", agency],
      ["delivery_mode", "Remise", deliveryMode], ["delivery_address", "Adresse de livraison", text], ["delivery_city", "Ville de livraison", text],
      ["delivery_country", "Pays de livraison", text], ["delivery_phone", "Téléphone de livraison", text], ["description", "Description", text],
      ["pricing_type", "Tarification", text], ["actual_weight", "Poids réel", weight], ["total", "Prix", price],
    ];
    const lines = fields.map(([key, label, format]) => ({ label, before: format(before[key]) || "non renseigné", after: format(after[key]) || "non renseigné" })).filter(line => line.before !== line.after);
    const ids = (value: unknown) => Array.isArray(value) ? value.map(String) : [];
    const old = ids(before.image_ids), current = ids(after.image_ids);
    const added = current.filter(id => !old.includes(id)).length, removed = old.filter(id => !current.includes(id)).length;
    const photos = [added && `${added} ajoutée${added > 1 ? "s" : ""}`, removed && `${removed} retirée${removed > 1 ? "s" : ""}`].filter(Boolean).join(", ");
    return photos ? [...lines, { label: "Photos", after: photos }] : lines;
  }
  if (event.kind === "PRICE_FINALIZED") {
    const decision = object(after.finalization);
    const final = price(decision.final_amount, after.currency), original = price(decision.original_amount, after.currency);
    if (!final) return [];
    return [decision.adjusted && original ? { label: "Prix", before: original, after: final } : { label: "Prix", after: final }];
  }
  if (event.kind === "CASH_COLLECTED") return [{ label: "Montant", after: price(after.amount, after.currency) }, { label: "Agence", after: agency(after.collecting_agency) }].filter(line => line.after);
  if (event.kind === "LABEL_ISSUED" || event.kind === "LABEL_REISSUED") return text(after.payment_state) ? [{ label: "Paiement indiqué", after: text(after.payment_state) }] : [];
  if (event.kind === "CANCELLED") return after.financial_follow_up ? [{ label: "Suivi financier", after: "nécessaire" }] : [];
  return [];
}
