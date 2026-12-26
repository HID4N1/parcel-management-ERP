/* eslint-disable @next/next/no-img-element -- Private authenticated images must bypass the public image optimizer. */
"use client";
import { useEffect, useRef, useState } from "react";
import { parcelsService, type Parcel, type ParcelOptions } from "@/services/parcels.service";
import { Drawer, QuoteDetails, amount, date, delivery, errorMessage } from "./shared";
import { ParcelEdit } from "./parcel-edit";
import { AgencyPicker } from "./parcel-fields";
import { StatusBadge } from "@/components/management/management-state";
import styles from "@/components/management/management.module.css";
import local from "./parcels.module.css";
const eventLabels: Record<string, string> = { REGISTERED: "Enregistrement", PRICE_FINALIZED: "Prix finalisé", UPDATED: "Modification", CASH_COLLECTED: "Encaissement espèces", CANCELLED: "Annulation", LABEL_ISSUED: "Émission d’étiquette", LABEL_REISSUED: "Réimpression" };

export function ParcelPanel({ id, admin, close, changed }: { id: number; admin: boolean; close: () => void; changed: () => void }) {
  const [parcel, setParcel] = useState<Parcel | null>(null), [options, setOptions] = useState<ParcelOptions | null>(null), [loading, setLoading] = useState(true), [error, setError] = useState(""), [notice, setNotice] = useState("");
  const [pending, setPending] = useState(false), [dirty, setDirty] = useState(false), [editBusy, setEditBusy] = useState(false), [confirm, setConfirm] = useState<"collect" | "cancel" | null>(null), [reason, setReason] = useState(""), [collectingAgency, setCollectingAgency] = useState(0);
  const operation = useRef(false), errorRef = useRef<HTMLParagraphElement>(null);
  useEffect(() => {
    let active = true;
    Promise.all([parcelsService.get(id), parcelsService.options()]).then(([parcel, options]) => { if (active) { setParcel(parcel); setOptions(options); setCollectingAgency(options.agencies.some(agency => agency.id === parcel.origin_agency) ? parcel.origin_agency : 0); } }).catch(error => { if (active) setError(errorMessage(error)); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [id]);
  function dismiss() { if (pending || editBusy) return; if (dirty && !window.confirm("Abandonner les modifications non enregistrées ?")) return; close(); }
  function saved(value: Parcel) { setParcel(value); setDirty(false); setConfirm(null); setNotice("Modifications enregistrées."); changed(); }
  async function reload() {
    if (dirty && !window.confirm("Abandonner les modifications et recharger la fiche ?")) return;
    setLoading(true); setError("");
    try { setParcel(await parcelsService.get(id)); setOptions(await parcelsService.options()); setDirty(false); setConfirm(null); }
    catch (error) { setError(errorMessage(error)); }
    finally { setLoading(false); }
  }
  async function execute(action: "collect" | "cancel" | "print") {
    if (!parcel || operation.current || dirty || editBusy) return;
    operation.current = true; setPending(true); setError(""); setNotice("");
    let printWindow: Window | null = null;
    try {
      if (action === "print") {
        printWindow = window.open("", "_blank");
        if (!printWindow) throw new Error("Autorisez l’ouverture de la fenêtre d’impression, puis réessayez.");
        printWindow.opener = null;
        printWindow.document.title = "Préparation de l’étiquette";
        printWindow.document.body.textContent = "Enregistrement de l’émission de l’étiquette…";
        const result = await parcelsService.issue(parcel);
        setParcel(result.parcel); changed();
        printWindow.location.replace(result.url);
        setNotice("Émission enregistrée. Le verrou reste actif même si vous annulez l’impression.");
      } else {
        const result = action === "collect" ? await parcelsService.collect(parcel, admin ? collectingAgency : undefined) : await parcelsService.cancel(parcel, reason);
        setParcel(result); setConfirm(null); changed(); setNotice(action === "collect" ? "Paiement en espèces enregistré." : "Colis annulé. Le paiement éventuel est conservé.");
      }
    } catch (error) {
      printWindow?.close();
      setError(error instanceof Error && !("status" in error) ? error.message : errorMessage(error)); requestAnimationFrame(() => errorRef.current?.focus());
    } finally { operation.current = false; setPending(false); }
  }
  const blocked = pending || editBusy || dirty;
  return <Drawer title={parcel?.tracking_number || "Détails du colis"} close={dismiss} footer={<button onClick={dismiss} disabled={pending || editBusy}>Fermer</button>}>
    {loading && <p role="status">Chargement du colis…</p>}
    {error && <p role="alert" tabIndex={-1} ref={errorRef} className={styles.error}>{error} <button onClick={() => void reload()} disabled={pending}>Recharger la fiche</button></p>}
    {notice && <p role="status" className={styles.success}>{notice}</p>}
    {parcel && options && <div className={local.details}>
      <div><StatusBadge label={parcel.status_label} tone={parcel.status === "CANCELLED" ? "danger" : "neutral"} /> <StatusBadge label={parcel.paid_at ? "Payé" : "Non payé"} tone={parcel.paid_at ? "active" : "danger"} /></div>
      <dl><div><dt>Expéditeur</dt><dd>{parcel.sender_snapshot.first_name} {parcel.sender_snapshot.last_name}<br />{parcel.sender_snapshot.phone}<br />{parcel.sender_snapshot.address} {parcel.sender_snapshot.city} {parcel.sender_snapshot.country}</dd></div><div><dt>Destinataire</dt><dd>{parcel.recipient_snapshot.first_name} {parcel.recipient_snapshot.last_name}<br />{parcel.recipient_snapshot.phone}<br />{parcel.recipient_snapshot.address} {parcel.recipient_snapshot.city} {parcel.recipient_snapshot.country}</dd></div><div><dt>Parcours</dt><dd>{parcel.origin_snapshot.name} → {parcel.destination_snapshot.name}</dd></div><div><dt>Agence d’enregistrement</dt><dd>{parcel.registration_snapshot.name}</dd></div><div><dt>Emplacement actuel</dt><dd>{options.agencies.find(agency => agency.id === parcel.current_agency)?.name || (parcel.current_agency === parcel.registration_agency ? parcel.registration_snapshot.name : `Agence ${parcel.current_agency}`)}</dd></div><div><dt>Remise</dt><dd>{delivery(parcel.delivery_mode)}{parcel.delivery_mode === "HOME_DELIVERY" && <><br />{parcel.delivery_address}<br />{parcel.delivery_city} {parcel.delivery_country}<br />{parcel.delivery_phone}</>}</dd></div><div><dt>Contenu</dt><dd>{parcel.description}</dd></div><div><dt>Enregistré le</dt><dd>{date(parcel.created_at)}</dd></div></dl>
      <QuoteDetails quote={parcel.pricing_snapshot} />
      <section><h3>Photos privées</h3><div className={local.images}>{parcel.images.map((image, index) => <figure className={local.image} key={image.id}><a href={image.url} target="_blank" rel="noreferrer"><img src={image.url} alt={`Photo du colis ${index + 1}`} /></a><figcaption>Photo {index + 1}</figcaption></figure>)}</div></section>
      {admin && parcel.label_issued_at && <p className={styles.warning}>Étiquette émise le {date(parcel.label_issued_at)}. Les étiquettes affichent le paiement constaté à leur émission ; l’état ci-dessus fait foi.</p>}
      {parcel.permissions.lock_reason && (admin || !parcel.label_issued_at || parcel.status === "CANCELLED") && <p className={styles.warning}>{parcel.permissions.lock_reason}</p>}
      {parcel.payment && <section><h3>Encaissement espèces</h3><p>{amount(parcel.payment.amount, parcel.payment.currency)} · {parcel.payment.collector_name}<br />{parcel.payment.agency_snapshot.name} · {date(parcel.payment.collected_at)}</p></section>}
      {parcel.financial_follow_up && <p className={styles.warning}>Annulation payée : un suivi financier est nécessaire. Aucun remboursement automatique n’a été effectué.</p>}
      {dirty && <p className={styles.warning}>Enregistrez les modifications avant d’encaisser ou d’imprimer.</p>}
      <section className={local.controls} aria-label="Actions du colis">
        {parcel.permissions.collect && <button className={styles.primary} disabled={blocked} onClick={() => setConfirm(confirm === "collect" ? null : "collect")}>Collecter le paiement</button>}
        {parcel.permissions.print && <button disabled={blocked} onClick={() => void execute("print")}>{pending ? "Traitement…" : parcel.label_issued_at ? "Réimprimer l’étiquette" : "Imprimer l’étiquette"}</button>}
        {parcel.permissions.cancel && <button className={styles.danger} disabled={blocked} onClick={() => setConfirm(confirm === "cancel" ? null : "cancel")}>Annuler le colis</button>}
      </section>
      {confirm && <form className={styles.form} onSubmit={event => { event.preventDefault(); void execute(confirm); }}><h3>{confirm === "collect" ? `Confirmer l’encaissement de ${amount(parcel.total, parcel.currency)} en espèces` : `Annuler ${parcel.tracking_number}`}</h3>{confirm === "collect" ? <><p>Un paiement intégral et unique sera enregistré. Le prix sera ensuite verrouillé.</p>{admin && <AgencyPicker label="Agence d’encaissement" value={collectingAgency} onChange={setCollectingAgency} options={options} />}</> : <><label>Motif obligatoire<textarea required maxLength={1000} value={reason} onChange={event => setReason(event.target.value)} /></label><p>Les paiements sont conservés. Une annulation payée nécessite un suivi financier.</p></>}<div className={styles.actions}><button type="button" disabled={pending} onClick={() => setConfirm(null)}>Revenir</button><button type="submit" className={confirm === "cancel" ? styles.danger : styles.primary} disabled={blocked || confirm === "collect" && admin && !collectingAgency}>{pending ? "Traitement…" : confirm === "collect" ? `Confirmer ${amount(parcel.total, parcel.currency)}` : "Confirmer l’annulation"}</button></div></form>}
      {parcel.permissions.edit && <ParcelEdit key={`${parcel.id}-${parcel.version}`} parcel={parcel} options={options} admin={admin} saved={saved} dirtyChange={setDirty} busyChange={setEditBusy} />}
      {admin && <section><h3>Historique</h3><ol className={local.history}>{(parcel.events || []).map(event => <li key={event.id}><strong>{eventLabels[event.kind] || event.kind}</strong><p>{event.actor_name} · {date(event.created_at)}</p>{event.reason && <p>Motif : {event.reason}</p>}<details><summary>Informations enregistrées</summary><pre>{JSON.stringify({ avant: event.before, après: event.after }, null, 2)}</pre></details></li>)}</ol></section>}
    </div>}
  </Drawer>;
}
