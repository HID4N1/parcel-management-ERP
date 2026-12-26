"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Drawer, amount, date } from "@/components/parcels/shared";
import { Popup } from "@/components/ui/popup";
import { paymentsService, type Payment } from "@/services/payments.service";
import styles from "@/components/management/management.module.css";
import local from "./payments.module.css";
import { paymentError } from "./errors";

export function PaymentPanel({ id, admin, close }: { id: number; admin: boolean; close: () => void }) {
  const [payment, setPayment] = useState<Payment | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    Promise.resolve().then(() => { if (!controller.signal.aborted) { setLoading(true); setError(""); } });
    paymentsService.get(id, controller.signal).then(value => { if (!controller.signal.aborted) setPayment(value); })
      .catch(error => { if (!controller.signal.aborted) setError(paymentError(error)); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [id, revision]);
  return <Drawer title="Détails du paiement" close={close} footer={<button onClick={close}>Fermer</button>}>
    {loading && <p role="status">Chargement du paiement…</p>}
    {error && <Popup tone="error" dismissible={!!payment} onClose={() => setError("")} action={<button onClick={() => setRevision(value => value + 1)}>Réessayer</button>}>{error}</Popup>}
    {payment && <div className={local.details}>
      <p className={local.total}>{amount(payment.amount, payment.currency)}</p>
      {payment.parcel_status === "CANCELLED" && <p className={styles.warning}>Ce colis a été annulé. L’encaissement est conservé. Aucun remboursement automatique n’a été effectué.</p>}
      <dl className={local.facts}>
        <div><dt>Référence du paiement</dt><dd>{payment.id}</dd></div>
        <div><dt>Numéro de suivi</dt><dd className={local.tracking}>{payment.tracking_number}</dd></div>
        <div><dt>Montant intégral</dt><dd className={local.number}>{amount(payment.amount, payment.currency)}</dd></div>
        <div><dt>Mode de paiement</dt><dd>Espèces</dd></div>
        <div><dt>Date d’encaissement</dt><dd><time dateTime={payment.collected_at}>{date(payment.collected_at)}</time></dd></div>
        <div><dt>Agence d’encaissement</dt><dd>{payment.agency_snapshot.name || "—"}</dd></div>
        <div><dt>Encaissé par</dt><dd>{payment.collector_name || "—"}</dd></div>
        <div><dt>Statut actuel du colis</dt><dd>{payment.parcel_status_label}</dd></div>
      </dl>
      {payment.can_open_parcel && <Link className={local.link} href={`/${admin ? "admin" : "agent"}/parcels?parcel=${payment.parcel}`}>Ouvrir le colis</Link>}
      <p className={local.hint}>Paiement en lecture seule. Horaires : Africa/Casablanca.</p>
    </div>}
  </Drawer>;
}
