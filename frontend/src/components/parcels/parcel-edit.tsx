"use client";
import { Popup } from "@/components/ui/popup";
import { ValidationProvider, FieldError, ParcelTextarea, validationErrors } from "./validation";
import { useCallback, useRef, useState } from "react";
import { ApiError } from "@/lib/api-client";
import { ClientPicker } from "./client-picker";
import { ImageUploader } from "./image-uploader";
import { RouteFields, PriceFields, quoteInput } from "./parcel-fields";
import { amount, delivery, errorMessage, useUnsaved } from "./shared";
import { AutomaticPrice } from "./automatic-price";
import { PriceFinalization } from "./price-finalization";
import { useParcelQuote } from "./use-parcel-quote";
import { validDecision, decisionPayload, effectiveDecision } from "@/lib/parcel-pricing";
import { parcelsService, type Parcel, type ParcelOptions, type ParcelInput, type ParcelImage, type Quote, type PriceDecision } from "@/services/parcels.service";
import type { Client } from "@/services/clients.service";
import styles from "@/components/management/management.module.css";
import local from "./parcels.module.css";

export function ParcelEdit({ parcel, options, admin, saved, dirtyChange, busyChange }: { parcel: Parcel; options: ParcelOptions; admin: boolean; saved: (parcel: Parcel) => void; dirtyChange: (dirty: boolean) => void; busyChange: (busy: boolean) => void }) {
  const [fields, setFields] = useState<Record<string,string>>({});
  const [draft, setDraft] = useState<ParcelInput>({ sender: parcel.sender, recipient: parcel.recipient, destination_agency: parcel.destination_agency, delivery_mode: parcel.delivery_mode, delivery_address: parcel.delivery_address, delivery_city: parcel.delivery_city, delivery_country: parcel.delivery_country, delivery_phone: parcel.delivery_phone, description: parcel.description, pricing_type: parcel.pricing_type, ...(parcel.pricing_type === "STANDARD" ? { actual_weight: parcel.actual_weight || "" } : { manual_amount: parcel.pricing_snapshot.manual_amount || parcel.total }), image_ids: parcel.images.map(image => image.id) });
  const [sender, setSender] = useState<Client | null>(parcel.sender_snapshot), [recipient, setRecipient] = useState<Client | null>(parcel.recipient_snapshot), [images, setImages] = useState<ParcelImage[]>(parcel.images.map(image => ({ ...image, attached: true })));
  const [dirty, setDirty] = useState(false), [pending, setPending] = useState(false), [uploadBusy, setUploadBusy] = useState(false), [reopened, setReopened] = useState(false), [error, setError] = useState("");
  const [decision, setDecision] = useState<PriceDecision>({ action: "", amount: "", reason: "" });
  const calculation = useParcelQuote(quoteInput(draft), reopened && !parcel.paid_at);
  const activeDecision = calculation.quote ? effectiveDecision(calculation.quote, decision) : decision;
  const ref = useRef<HTMLFormElement>(null), errorRef = useRef<HTMLParagraphElement>(null), submitting = useRef(false);
  useUnsaved(dirty);
  const uploadState = useCallback((busy: boolean) => { setUploadBusy(busy); busyChange(busy); }, [busyChange]);
  function mark() { setDirty(true); dirtyChange(true); setError(""); }
  function change(values: Partial<ParcelInput>) { mark(); setDraft(current => ({ ...current, ...values })); if (Object.keys(values).some(key => !['description', 'reason'].includes(key))) setDecision(current => ({ ...current, action: "" })); }
  function fail(error: unknown) { setFields(validationErrors(error)); setError(errorMessage(error)); requestAnimationFrame(() => errorRef.current?.focus()); }
  async function save() {
    if (submitting.current || !ref.current?.reportValidity()) return;
    if (!sender || !recipient || !images.length) { setError("Clients et au moins une photo obligatoires."); return; }
    if (reopened && (!validDecision(calculation.quote, activeDecision) || calculation.pending)) { setError("Finalisez explicitement le prix avant d’enregistrer."); return; }
    submitting.current = true; setPending(true); busyChange(true); setError("");
    try {
      const result = await parcelsService.update(parcel.id, { ...draft, sender: sender.id, recipient: recipient.id, image_ids: images.map(image => image.id), version: parcel.version, ...(reopened ? { ...decisionPayload(activeDecision), quote_token: calculation.quote!.quote_token } : {}) });
      setDirty(false); dirtyChange(false); saved(result);
    } catch (error) {
      if (error instanceof ApiError && error.code === "quote_changed" && error.details) {
        const updated = error.details as Quote;
        if (updated.quote.pricing_type === "FORFAIT" && updated.quote.manual_amount !== draft.manual_amount) setDraft(current => ({ ...current, manual_amount: updated.quote.manual_amount || updated.quote.final_amount }));
        else calculation.accept(updated);
        setDecision(current => ({ ...current, action: "" })); setError("Tarif actualisé : confirmez de nouveau le prix final.");
      } else fail(error);
    } finally { submitting.current = false; setPending(false); busyChange(false); }
  }
  const locked = !!parcel.paid_at || !reopened;
  const editOptions: ParcelOptions = options.agencies.some(agency => agency.id === parcel.destination_agency) ? options : { ...options, agencies: [...options.agencies, { ...parcel.destination_snapshot, name: `${parcel.destination_snapshot.name} (agence inactive, conservée)`, is_hub: false }] };
  return <ValidationProvider errors={fields}><section><h3>Modifier le colis</h3>{!parcel.paid_at && !reopened && <><p>Le prix convenu est conservé. Pour modifier les clients, le parcours ou le tarif, rouvrez sa finalisation.</p><button type="button" disabled={pending || uploadBusy} onClick={() => { setReopened(true); mark(); }}>Rouvrir Prix et paiement</button></>}
    <div className={styles.form}><ClientPicker label="Expéditeur" sender value={sender} disabled={locked || pending} onChange={client => { setSender(client); setDecision(current => ({ ...current, action: "" })); mark(); }} /><ClientPicker label="Destinataire" value={recipient} disabled={locked || pending} onChange={client => { setRecipient(client); setDecision(current => ({ ...current, action: "" })); mark(); }} /></div>
    <form ref={ref} className={styles.form} onSubmit={event => { event.preventDefault(); void save(); }}><fieldset disabled={pending} className={styles.form}><legend>Détails autorisés</legend>
      {locked ? <dl className={local.summary}>
        <div><dt>Origine</dt><dd>{parcel.origin_snapshot.name}</dd></div>
        <div><dt>Agence d’enregistrement</dt><dd>{parcel.registration_snapshot.name}</dd></div>
        <div><dt>Agence de destination</dt><dd>{parcel.destination_snapshot.name} · {parcel.destination_snapshot.city} ({parcel.destination_snapshot.country})</dd></div>
        <div><dt>Mode de remise</dt><dd>{delivery(draft.delivery_mode)}</dd></div>
        {draft.delivery_mode === "HOME_DELIVERY" && <>
          <div><dt>Adresse de livraison</dt><dd>{draft.delivery_address}</dd></div>
          <div><dt>Ville de livraison</dt><dd>{draft.delivery_city}</dd></div>
          <div><dt>Pays de livraison</dt><dd>{draft.delivery_country}</dd></div>
          <div><dt>Téléphone de livraison</dt><dd>{draft.delivery_phone}</dd></div>
        </>}
      </dl> : <RouteFields value={draft} change={change} options={editOptions} editing />}
      <ParcelTextarea name="description" label="Description" value={draft.description} onChange={description => change({ description })} />
      <ImageUploader minimum={1} images={images} options={options} onChange={images => { setImages(images); mark(); }} onBusy={uploadState} /><FieldError name="image_ids" />
      {locked ? <dl className={local.summary}>
        <div><dt>Type de tarification</dt><dd>{draft.pricing_type}</dd></div>
        {draft.pricing_type === "STANDARD" ? <div><dt>Poids réel</dt><dd>{draft.actual_weight || "—"} kg</dd></div> : <div><dt>Montant final</dt><dd>{amount(draft.manual_amount || parcel.total, parcel.currency)}</dd></div>}
      </dl> : <PriceFields value={draft} change={change} />}
      {admin && <ParcelTextarea name="reason" label="Motif de modification obligatoire" value={draft.reason || ""} onChange={reason => change({ reason })} />}
      {reopened && !parcel.paid_at && <><h4>Prix et paiement</h4><AutomaticPrice calculation={calculation} />{calculation.quote && <PriceFinalization quote={calculation.quote} decision={decision} change={value => { setDecision(value); mark(); }} />}<p>L’encaissement éventuel reste une action séparée sur cette fiche.</p></>}
      <button className={styles.primary} type="submit" disabled={uploadBusy || !dirty || reopened && (!validDecision(calculation.quote, activeDecision) || calculation.pending)}>{pending ? "Enregistrement…" : "Enregistrer les modifications"}</button>
    </fieldset>{error && <Popup tone="error" onClose={() => setError("")} messageRef={errorRef}>{error}</Popup>}</form>
  </section></ValidationProvider>;
}
