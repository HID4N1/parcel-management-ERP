/* eslint-disable @next/next/no-img-element -- Private authenticated images must bypass the public image optimizer. */
"use client";
import { askConfirmation, Popup } from "@/components/ui/popup";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { parcelsService, type Parcel, type ParcelOptions } from "@/services/parcels.service";
import { Drawer, QuoteDetails, amount, date, delivery, errorMessage } from "./shared";
import { ParcelEdit } from "./parcel-edit";
import { AgencyPicker } from "./parcel-fields";
import { historyLines } from "@/lib/parcel-history";
import { StatusBadge } from "@/components/management/management-state";
import styles from "@/components/management/management.module.css";
import local from "./parcels.module.css";
const eventLabels: Record<string, string> = { REGISTERED: "Enregistrement", PRICE_FINALIZED: "Prix finalisé", UPDATED: "Modification", CASH_COLLECTED: "Encaissement espèces", CANCELLED: "Annulation", LABEL_ISSUED: "Émission d’étiquette", LABEL_REISSUED: "Réimpression" };

function Fold({ title, hint, children }: { title: string; hint?: string; children: ReactNode }) {
  return <details className={local.fold}><summary><span>{title}</span>{hint && <small>{hint}</small>}</summary><div className={local.foldBody}>{children}</div></details>;
}
function Person({ label, client }: { label: string; client: Parcel["sender_snapshot"] }) {
  return <div><dt>{label}</dt><dd><strong>{client.first_name} {client.last_name}</strong><br /><a href={`tel:${client.phone}`}>{client.phone}</a></dd></div>;
}
const place = (client: Parcel["sender_snapshot"]) => [client.address, client.city, client.country].filter(Boolean).join(", ");

export function ParcelPanel({ id, admin, close, changed }: { id: number; admin: boolean; close: () => void; changed: () => void }) {
  const [parcel, setParcel] = useState<Parcel | null>(null), [options, setOptions] = useState<ParcelOptions | null>(null), [loading, setLoading] = useState(true), [error, setError] = useState(""), [notice, setNotice] = useState("");
  const [pending, setPending] = useState(false), [dirty, setDirty] = useState(false), [editBusy, setEditBusy] = useState(false), [confirm, setConfirm] = useState<"collect" | "cancel" | null>(null), [reason, setReason] = useState(""), [collectingAgency, setCollectingAgency] = useState(0);
  const [editing, setEditing] = useState(false);
  const confirmRef = useRef<HTMLHeadingElement>(null);
  const operation = useRef(false), errorRef = useRef<HTMLParagraphElement>(null);
  useEffect(() => {
    let active = true;
    Promise.all([parcelsService.get(id), parcelsService.options()]).then(([parcel, options]) => { if (active) { setParcel(parcel); setOptions(options); setCollectingAgency(options.agencies.some(agency => agency.id === parcel.origin_agency) ? parcel.origin_agency : 0); } }).catch(error => { if (active) setError(errorMessage(error)); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [id]);
  useEffect(() => { if (confirm) { confirmRef.current?.focus(); confirmRef.current?.scrollIntoView({ block: "nearest" }); } }, [confirm]);
  async function stopEditing() { if (editBusy || dirty && !(await askConfirmation("Abandonner les modifications non enregistrées ?"))) return; setDirty(false); setEditing(false); }
  async function dismiss() { if (pending || editBusy) return; if (dirty && !(await askConfirmation("Abandonner les modifications non enregistrées ?"))) return; close(); }
  function saved(value: Parcel) { setParcel(value); setDirty(false); setConfirm(null); setEditing(false); setNotice("Modifications enregistrées."); changed(); }
  async function reload() {
    if (dirty && !(await askConfirmation("Abandonner les modifications et recharger la fiche ?", "Recharger"))) return;
    setLoading(true); setError("");
    try { setParcel(await parcelsService.get(id)); setOptions(await parcelsService.options()); setDirty(false); setConfirm(null); setEditing(false); }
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
  const location = parcel && (options?.agencies.find(agency => agency.id === parcel.current_agency)?.name || (parcel.current_agency === parcel.registration_agency ? parcel.registration_snapshot.name : `Agence ${parcel.current_agency}`));
  const footer = editing ? <button onClick={stopEditing} disabled={editBusy}>Revenir à la fiche</button>
    : parcel && !confirm ? <>
      {parcel.permissions.print && <button disabled={blocked} onClick={() => void execute("print")}>{pending ? "Traitement…" : parcel.label_issued_at ? "Réimprimer l’étiquette" : "Imprimer l’étiquette"}</button>}
      {parcel.permissions.collect && <button className={styles.primary} disabled={blocked} onClick={() => setConfirm("collect")}>Collecter le paiement</button>}
      {!parcel.permissions.print && !parcel.permissions.collect && <button onClick={dismiss} disabled={pending}>Fermer</button>}
    </> : undefined;
  return <Drawer title={parcel?.tracking_number || "Détails du colis"} close={dismiss} footer={footer}>
    {loading && <p role="status">Chargement du colis…</p>}
    {error && <Popup tone="error" onClose={() => setError("")} messageRef={errorRef} action={<button type="button" onClick={() => void reload()} disabled={pending}>Recharger la fiche</button>}>{error}</Popup>}
    {notice && <Popup tone="success" onClose={() => setNotice("")}>{notice}</Popup>}
    {parcel && options && editing && <div className={local.details}><ParcelEdit key={`${parcel.id}-${parcel.version}`} parcel={parcel} options={options} admin={admin} saved={saved} dirtyChange={setDirty} busyChange={setEditBusy} /></div>}
    {parcel && options && !editing && <div className={local.details}>
      <div className={local.panelTop}>
        <div className={local.badges}><StatusBadge label={parcel.status_label} tone={parcel.status === "CANCELLED" ? "danger" : "neutral"} /><StatusBadge label={parcel.paid_at ? "Payé" : "Non payé"} tone={parcel.paid_at ? "active" : "danger"} /></div>
        <strong className={local.panelTotal}>{amount(parcel.total, parcel.currency)}</strong>
      </div>
      {parcel.financial_follow_up && <p className={styles.warning}>Annulation payée : un suivi financier est nécessaire. Aucun remboursement automatique n’a été effectué.</p>}
      {confirm && <form className={`${styles.form} ${local.confirmBox}`} onSubmit={event => { event.preventDefault(); void execute(confirm); }}>
        <h3 ref={confirmRef} tabIndex={-1}>{confirm === "collect" ? `Confirmer l’encaissement de ${amount(parcel.total, parcel.currency)} en espèces` : `Annuler ${parcel.tracking_number}`}</h3>
        {confirm === "collect" ? <><p>Un paiement intégral et unique sera enregistré. Le prix sera ensuite verrouillé.</p>{admin && <AgencyPicker label="Agence d’encaissement" value={collectingAgency} onChange={setCollectingAgency} options={options} />}</>
          : <><label>Motif obligatoire<textarea required maxLength={1000} value={reason} onChange={event => setReason(event.target.value)} /></label><p>Les paiements sont conservés. Une annulation payée nécessite un suivi financier.</p></>}
        <div className={styles.actions}><button type="button" disabled={pending} onClick={() => setConfirm(null)}>Revenir</button><button type="submit" className={confirm === "cancel" ? styles.danger : styles.primary} disabled={blocked || confirm === "collect" && admin && !collectingAgency}>{pending ? "Traitement…" : confirm === "collect" ? `Confirmer ${amount(parcel.total, parcel.currency)}` : "Confirmer l’annulation"}</button></div>
      </form>}
      <dl className={local.facts}>
        <div><dt>Origine</dt><dd>{parcel.origin_snapshot.name}</dd></div>
        <div><dt>Destination</dt><dd>{parcel.destination_snapshot.name}</dd></div>
        <Person label="Expéditeur" client={parcel.sender_snapshot} />
        <Person label="Destinataire" client={parcel.recipient_snapshot} />
        <div><dt>Emplacement actuel</dt><dd>{location}</dd></div>
        <div><dt>Remise</dt><dd>{delivery(parcel.delivery_mode)}{parcel.delivery_mode === "HOME_DELIVERY" && <><br />{parcel.delivery_address}<br />{parcel.delivery_city} {parcel.delivery_country}<br /><a href={`tel:${parcel.delivery_phone}`}>{parcel.delivery_phone}</a></>}</dd></div>
      </dl>
      <section className={local.contents}><h3>Contenu</h3><p>{parcel.description}</p>
        <div className={local.thumbs}>{parcel.images.map((image, index) => <a key={image.id} href={image.url} target="_blank" rel="noreferrer"><img src={image.url} alt={`Photo du colis ${index + 1}, ouvrir en grand`} /></a>)}</div>
      </section>
      <div>
        <Fold title="Tarif et paiement" hint={parcel.paid_at ? "Payé en espèces" : "Non payé"}>
          <QuoteDetails quote={parcel.pricing_snapshot} />
          {parcel.payment && <p>Encaissé : {amount(parcel.payment.amount, parcel.payment.currency)}, par {parcel.payment.collector_name}<br />{parcel.payment.agency_snapshot.name}, le {date(parcel.payment.collected_at)}</p>}
        </Fold>
        <Fold title="Enregistrement et étiquette" hint={date(parcel.created_at)}>
          <dl className={local.facts}>
            <div><dt>Agence d’enregistrement</dt><dd>{parcel.registration_snapshot.name}</dd></div>
            <div><dt>Étiquette</dt><dd>{parcel.label_issued_at ? `Émise le ${date(parcel.label_issued_at)}` : "Non émise"}</dd></div>
            <div><dt>Adresse de l’expéditeur</dt><dd>{place(parcel.sender_snapshot) || "Non renseignée"}</dd></div>
            <div><dt>Adresse du destinataire</dt><dd>{place(parcel.recipient_snapshot) || "Non renseignée"}</dd></div>
          </dl>
          {admin && parcel.label_issued_at && <p>Les étiquettes affichent le paiement constaté à leur émission ; cette fiche fait foi.</p>}
        </Fold>
        {admin && <Fold title="Historique" hint={`${(parcel.events || []).length} événement${(parcel.events || []).length > 1 ? "s" : ""}`}><ol className={local.history}>{(parcel.events || []).map(event => <li key={event.id}><strong>{eventLabels[event.kind] || event.kind}</strong><p className={local.meta}>{event.actor_name}, le {date(event.created_at)}</p>{event.reason && <p>Motif : {event.reason}</p>}{historyLines(event, amount).map(line => <p key={line.label}>{line.label} : {line.before && <><span className={local.previous}>{line.before}</span> <span aria-hidden="true">→</span><span className={local.srOnly}> remplacé par</span> </>}{line.after}</p>)}</li>)}</ol></Fold>}
      </div>
      {parcel.permissions.lock_reason && <p className={local.pricingState}>{parcel.permissions.lock_reason}</p>}
      {!confirm && (parcel.permissions.edit || parcel.permissions.cancel) && <div className={local.panelActions}>
        {parcel.permissions.edit && <button disabled={blocked} onClick={() => { setNotice(""); setError(""); setEditing(true); }}>Modifier le colis</button>}
        {parcel.permissions.cancel && <button className={local.quietDanger} disabled={blocked} onClick={() => setConfirm("cancel")}>Annuler le colis</button>}
      </div>}
    </div>}
  </Drawer>;
}
