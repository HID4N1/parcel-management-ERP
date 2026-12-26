"use client";
import { Popup } from "@/components/ui/popup";
import Link from "next/link";
import { useRef, useState } from "react";
import { parcelsService, type Parcel } from "@/services/parcels.service";
import { issueAndPrint } from "./print-label";
import { amount, errorMessage } from "./shared";
import local from "./parcels.module.css";
import styles from "@/components/management/management.module.css";

export function TicketStep({ initial }: { initial: Parcel }) {
  const [parcel, setParcel] = useState(initial), [pending, setPending] = useState(false), [error, setError] = useState(""), [notice, setNotice] = useState("");
  const operation = useRef(false);
  async function print() {
    if (operation.current) return;
    operation.current = true; setPending(true); setError("");
    try { await issueAndPrint(parcel, setParcel); setNotice("Émission enregistrée. Annuler le dialogue d’impression conserve le verrou."); }
    catch (error) { setError(error instanceof Error && !("status" in error) ? error.message : errorMessage(error)); try { setParcel(await parcelsService.get(parcel.id)); } catch { /* Keep the saved parcel; a later retry can reload it. */ } }
    finally { operation.current = false; setPending(false); }
  }
  return <div className={styles.form}><div className={local.registered}><p role="status">Colis enregistré<strong className={local.tracking}>{parcel.tracking_number}</strong></p>
      <dl className={local.summary}>
        <div><dt>Expéditeur</dt><dd>{parcel.sender_snapshot.first_name} {parcel.sender_snapshot.last_name}</dd></div>
        <div><dt>Destinataire</dt><dd>{parcel.recipient_snapshot.first_name} {parcel.recipient_snapshot.last_name}</dd></div>
        <div><dt>Destination</dt><dd>{parcel.destination_snapshot.name}</dd></div>
        <div><dt>Prix final</dt><dd className={local.total}>{amount(parcel.total, parcel.currency)}</dd></div>
        <div><dt>Paiement</dt><dd className={parcel.paid_at ? local.paid : local.unpaid}>{parcel.paid_at ? "Payé — espèces" : "Non payé"}</dd></div>
      </dl></div>
    {parcel.label_issued_at && <p className={styles.warning}>Étiquette déjà émise : les modifications Agent sont verrouillées.</p>}
    <p>Étiquette 100 × 150 mm. L’émission est enregistrée avant le dialogue d’impression. Un colis non payé peut être imprimé.</p>
    <div className={local.uploads}>{parcel.permissions.print && <button className={styles.primary} disabled={pending} onClick={() => void print()}>{pending ? "Préparation…" : parcel.label_issued_at ? "Réimprimer l’étiquette" : "Imprimer l’étiquette"}</button>}
      {/* Full navigation: a fresh form with a new submission key. */}
      <button type="button" disabled={pending} onClick={() => { const url = new URL(window.location.href); url.search = ""; window.location.href = url.href; }}>Enregistrer un autre colis</button></div>
    {notice && <Popup tone="success" onClose={() => setNotice("")}>{notice}</Popup>}{error && <Popup tone="error" onClose={() => setError("")}>{error}</Popup>}
    <Link className={local.recordLink} href={`/agent/parcels?parcel=${parcel.id}`}>Ouvrir la fiche du colis</Link>
  </div>;
}
