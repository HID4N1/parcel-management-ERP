"use client";

import { askConfirmation, guardLinkClick } from "@/components/ui/popup";
import { createPortal } from "react-dom";
import { useEffect, useRef, type ReactNode } from "react";
import { ApiError } from "@/lib/api-client";
import type { Quote } from "@/services/parcels.service";
import styles from "@/components/management/management.module.css";
import local from "./parcels.module.css";

const fieldNames: Record<string, string> = { sender: "Expéditeur", recipient: "Destinataire", origin_agency: "Origine", destination_agency: "Destination", description: "Description", image_ids: "Photos", file: "Photo", actual_weight: "Poids réel", manual_amount: "Montant forfaitaire", final_amount: "Prix final", price_action: "Prix final", adjustment_reason: "Motif de l’ajustement", payment_choice: "Paiement", cash_acknowledged: "Réception des espèces", expected_total: "Montant reçu", delivery_address: "Adresse", delivery_city: "Ville", delivery_country: "Pays", delivery_phone: "Téléphone", reason: "Motif", version: "Version", non_field_errors: "Formulaire" };
export function errorMessage(error: unknown) {
  if (error instanceof ApiError) {
    const fields = error.details && typeof error.details === "object" ? Object.entries(error.details).map(([key, value]) => `${fieldNames[key] || "Saisie"} : ${Array.isArray(value) ? value.join(" ") : String(value)}`).join(" · ") : "";
    return fields || error.message;
  }
  return "Une erreur est survenue. Réessayez.";
}
export const amount = (value: string, currency = "MAD") => {
  const [whole, fraction = ""] = value.split(".");
  return new Intl.NumberFormat("fr-MA", { style: "currency", currency }).formatToParts(BigInt(whole)).map(part => part.type === "fraction" ? fraction.padEnd(2, "0").slice(0, 2) : part.value).join("");
};
export const date = (value: string) => new Intl.DateTimeFormat("fr-MA", { dateStyle: "short", timeStyle: "short", timeZone: "Africa/Casablanca" }).format(new Date(value));
export const delivery = (value: string) => value === "PICKUP" ? "Retrait en agence" : "Livraison à domicile";
export function QuoteDetails({ quote }: { quote: Quote["quote"] }) {
  return <div className={local.quote}>
    <p>{quote.pricing_type} · {delivery(quote.delivery_mode)}</p>
    <strong>{amount(quote.final_amount, quote.currency)}</strong>
    {quote.pricing_type === "STANDARD" && <p>Poids réel : {quote.actual_weight} kg · arrondi : {quote.rounded_weight} kg · facturé : {quote.billable_weight} kg × {quote.applied_rate} MAD/kg</p>}
  </div>;
}

export function useUnsaved(dirty: boolean) {
  useEffect(() => {
    if (!dirty) return;
    function unload(event: BeforeUnloadEvent) { event.preventDefault(); }
    type Traversal = Event & { navigationType?: string; destination?: { url: string; key: string } };
    const navigation = (window as unknown as { navigation?: EventTarget & { traverseTo: (key: string) => unknown } }).navigation;
    let leaving = false;
    function traverse(event: Event) {
      const { navigationType, destination, cancelable } = event as Traversal;
      if (leaving || navigationType !== "traverse" || !destination || !cancelable || new URL(destination.url).pathname === window.location.pathname) return;
      event.preventDefault();
      void askConfirmation("Quitter cette page ? Les modifications non enregistrées seront perdues.", "Quitter la page").then(accepted => { if (accepted) { leaving = true; navigation?.traverseTo(destination.key); } });
    }
    navigation?.addEventListener("navigate", traverse);
    window.addEventListener("beforeunload", unload); document.addEventListener("click", guardLinkClick, true);
    return () => { navigation?.removeEventListener("navigate", traverse); window.removeEventListener("beforeunload", unload); document.removeEventListener("click", guardLinkClick, true); };
  }, [dirty]);
}

export function Drawer({ title, close, children, footer }: { title: string; close: () => void; children: ReactNode; footer?: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null), closeRef = useRef<HTMLButtonElement>(null), previous = useRef<Element | null>(null);
  useEffect(() => {
    previous.current = document.activeElement; closeRef.current?.focus();
    const overflow = document.body.style.overflow; document.body.style.overflow = "hidden";
    const shell = document.querySelector<HTMLElement>(".app-shell");
    const previousInert = shell?.inert || false;
    if (shell) shell.inert = true;
    return () => { document.body.style.overflow = overflow; if (shell) shell.inert = previousInert; if (previous.current instanceof HTMLElement) previous.current.focus(); };
  }, []);
  useEffect(() => {
    function key(event: KeyboardEvent) {
      if (event.key === "Escape") { event.preventDefault(); close(); }
      if (event.key !== "Tab") return;
      const nodes = [...(ref.current?.querySelectorAll<HTMLElement>('button:not(:disabled),a[href],input:not(:disabled),textarea:not(:disabled),select:not(:disabled),summary,[tabindex="0"]') || [])].filter(node => node.getClientRects().length);
      const first = nodes[0], last = nodes.at(-1);
      if (event.shiftKey && (document.activeElement === first || !ref.current?.contains(document.activeElement))) { event.preventDefault(); last?.focus(); }
      else if (!event.shiftKey && (document.activeElement === last || !ref.current?.contains(document.activeElement))) { event.preventDefault(); first?.focus(); }
    }
    document.addEventListener("keydown", key); return () => document.removeEventListener("keydown", key);
  }, [close]);
  return createPortal(<div className={`${styles.page} ${styles.backdrop}`} onMouseDown={event => { if (event.target === event.currentTarget) close(); }}><div className={`${styles.drawer} ${local.drawer}`} ref={ref} role="dialog" aria-modal="true" aria-labelledby="parcel-panel-title"><div className={styles.drawerHead}><h2 id="parcel-panel-title">{title}</h2><button onClick={close} ref={closeRef} aria-label="Fermer le panneau">×</button></div><div className={styles.body}>{children}</div>{footer && <div className={styles.footer}>{footer}</div>}</div></div>, document.body);
}
