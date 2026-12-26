"use client";

import { Popup } from "@/components/ui/popup";
import { FieldError, ParcelTextarea, ValidationProvider, validationErrors } from "./validation";
import { useEffect, useRef, useState } from "react";
import { ApiError } from "@/lib/api-client";
import { createClientId } from "@/lib/client-id";
import { MobileMenuButton } from "@/components/layout/app-shell";
import { ClientPicker } from "./client-picker";
import { ImageUploader } from "./image-uploader";
import { RouteFields, PriceFields, quoteInput } from "./parcel-fields";
import { AutomaticPrice } from "./automatic-price";
import { useParcelQuote } from "./use-parcel-quote";
import { PriceFinalization } from "./price-finalization";
import { OptionGroup } from "./option-group";
import { TicketStep } from "./ticket-step";
import { RegistrationSteps, RegistrationSummary, stepTitles } from "./registration-progress";
import { RegistrationReview } from "./registration-review";
import { agreedAmount, validDecision, decisionPayload, effectiveDecision } from "@/lib/parcel-pricing";
import { errorMessage, useUnsaved } from "./shared";
import { parcelsService, type Parcel, type ParcelInput, type ParcelOptions, type ParcelImage, type PriceDecision, type Quote } from "@/services/parcels.service";
import type { Client } from "@/services/clients.service";
import styles from "@/components/management/management.module.css";
import local from "./parcels.module.css";

const empty: ParcelInput = { sender: 0, recipient: 0, destination_agency: 0, delivery_mode: "PICKUP", delivery_address: "", delivery_city: "", delivery_country: "MA", delivery_phone: "", description: "", pricing_type: "STANDARD", actual_weight: "", image_ids: [] };
export function ParcelRegistration() {
  const [options, setOptions] = useState<ParcelOptions | null>(null), [loadError, setLoadError] = useState("");
  const [fields, setFields] = useState<Record<string,string>>({});
  const [clientDraftDirty, setClientDraftDirty] = useState(false);
  const [step, setStep] = useState(0), [draft, setDraft] = useState<ParcelInput>(empty), [sender, setSender] = useState<Client | null>(null), [recipient, setRecipient] = useState<Client | null>(null), [images, setImages] = useState<ParcelImage[]>([]);
  const [pending, setPending] = useState(false), [uploadBusy, setUploadBusy] = useState(false), [error, setError] = useState(""), [created, setCreated] = useState<Parcel | null>(null);
  const [decision, setDecision] = useState<PriceDecision>({ action: "", amount: "", reason: "" }), [paymentChoice, setPaymentChoice] = useState<"UNPAID" | "PAID">("UNPAID");
  const calculation = useParcelQuote(quoteInput(draft), !created);
  const quote = calculation.quote;
  const canCollect = !!options?.registration_agency && (!options.is_hub || draft.origin_agency === options.registration_agency.id || draft.destination_agency === options.registration_agency.id);
  const activeDecision = quote ? effectiveDecision(quote, decision) : decision;
  const finalValid = validDecision(quote, activeDecision) && (paymentChoice === "UNPAID" || canCollect);
  const agencyName = (id?: number) => options?.agencies.find(agency => agency.id === id)?.name;
  const origin = options?.is_hub ? agencyName(draft.origin_agency) : options?.registration_agency?.name;
  const destination = agencyName(draft.destination_agency);
  const agreed = quote ? agreedAmount(quote, activeDecision) : "";
  // What the Agent last reviewed: any difference sends them back through "Prix et paiement".
  const reviewKey = quote && finalValid ? `${quote.quote_token}|${agreed}` : "";
  const [reviewed, setReviewed] = useState("");
  const continueRef = useRef<HTMLButtonElement>(null);
  const region = useRef<HTMLDivElement>(null), errorRef = useRef<HTMLParagraphElement>(null), title = useRef<HTMLHeadingElement>(null), submissionKey = useRef(""), submitting = useRef(false);
  useUnsaved(!created && (clientDraftDirty || !!sender || !!recipient || !!draft.description || images.length > 0));
  useEffect(() => { void load(); }, []);
  useEffect(() => { title.current?.focus(); }, [step]);
  async function load() {
    setLoadError("");
    try {
      const params = new URLSearchParams(window.location.search);
      if (params.has("parcel")) {
        const id = Number(params.get("parcel"));
        if (!Number.isInteger(id) || id <= 0) throw new Error("Identifiant du colis enregistré invalide.");
        setCreated(await parcelsService.get(id)); setStep(6); return;
      }
      submissionKey.current ||= createClientId(); setOptions(await parcelsService.options());
    } catch (error) { setLoadError(error instanceof Error && !(error instanceof ApiError) ? error.message : errorMessage(error)); }
  }
  function fail(message: string) { setError(message); requestAnimationFrame(() => errorRef.current?.focus()); }
  function change(values: Partial<ParcelInput>) { setDraft(current => ({ ...current, ...values })); if (Object.keys(values).some(key => key !== "description")) setDecision(current => ({ ...current, action: "" })); setError(""); setFields({}); }
  function valid() {
    const controls = region.current?.querySelectorAll<HTMLInputElement | HTMLSelectElement>('input[required],select[required],textarea[required]');
    for (const input of controls || []) { if (!input.closest("[hidden]") && !input.checkValidity()) { input.reportValidity(); input.focus(); return false; } }
    return true;
  }
  function selectClient(client: Client | null, update: (client: Client | null) => void) {
    update(client); setDecision(current => ({ ...current, action: "" })); setError("");
    if (client) requestAnimationFrame(() => continueRef.current?.focus());
  }
  function goBack(target: number) { setReviewed(step === 5 ? reviewKey : ""); setError(""); setStep(target); }
  function next() {
    setError("");
    if (step === 0 && !sender) { fail("Créez ou sélectionnez l’expéditeur."); return; }
    if (step === 0 && !sender?.identity_number?.trim()) { fail("Un Admin doit compléter l’identité de l’expéditeur."); return; }
    if (step === 1 && !recipient) { fail("Créez ou sélectionnez le destinataire."); return; }
    if (!valid()) return;
    if (step === 3 && (!images.length || uploadBusy)) { fail("Ajoutez au moins une photo et terminez les dépôts."); return; }
    if (step >= 3 && (!quote || calculation.pending)) { fail("Attendez un calcul valide du tarif actuel."); return; }
    if (step === 4 && !finalValid) { fail("Vérifiez le prix final et le paiement avant de continuer."); return; }
    if (reviewed && step < 4) { setStep(reviewKey === reviewed ? 5 : 4); setReviewed(""); return; }
    setReviewed(""); setStep(value => Math.min(5, value + 1));
  }
  async function submit() {
    if (submitting.current || !quote || calculation.pending || !sender || !recipient || !finalValid || !valid()) return;
    submitting.current = true; setPending(true); setError("");
    try {
      const result = await parcelsService.create({ ...draft, sender: sender.id, recipient: recipient.id, image_ids: images.map(image => image.id), quote_token: quote.quote_token, submission_key: submissionKey.current, ...decisionPayload(activeDecision), payment_choice: paymentChoice as "UNPAID" | "PAID", ...(paymentChoice === "PAID" ? { expected_total: agreedAmount(quote, activeDecision) } : {}) });
      const url = new URL(window.location.href); url.searchParams.set("parcel", String(result.id)); window.history.replaceState(null, "", url);
      setCreated(result); setStep(6);
    } catch (error) {
      if (error instanceof ApiError && error.code === "quote_changed" && error.details) {
        const updated = error.details as Quote;
        if (updated.quote.pricing_type === "FORFAIT" && updated.quote.manual_amount !== draft.manual_amount) setDraft(current => ({ ...current, manual_amount: updated.quote.manual_amount || updated.quote.final_amount }));
        else calculation.accept(updated);
        setDecision(current => ({ ...current, action: "" })); setPaymentChoice("UNPAID"); setStep(4);
        fail("Le tarif a changé ou a expiré. Vérifiez le montant actualisé et confirmez de nouveau le prix et l’encaissement éventuel.");
      }
      else { setFields(validationErrors(error)); fail(errorMessage(error)); }
    } finally { submitting.current = false; setPending(false); }
  }
  if (created) return <section className={`${styles.page} ${local.workflow}`}><div className={styles.heading}><MobileMenuButton /><div><h1>Étiquette du colis</h1></div></div><RegistrationSteps step={6} /><TicketStep initial={created} /></section>;
  return <section className={`${styles.page} ${local.workflow}`}><div className={styles.heading}><MobileMenuButton /><div><h1>Enregistrer un colis</h1><p>Créez un colis individuel depuis votre agence.</p></div></div>
    {loadError && <Popup tone="error" dismissible={false} action={<button type="button" onClick={() => void load()}>Réessayer</button>}>{loadError}</Popup>}
    {!options && !loadError && <p role="status">Chargement des agences…</p>}
    {options && <><RegistrationSteps step={step} disabled={pending || uploadBusy} onSelect={goBack} /><div className={local.columns}><div className={local.main}><h2 ref={title} tabIndex={-1}>{stepTitles[step]}</h2><ValidationProvider errors={fields}><div className={styles.form} ref={region} aria-busy={pending}>
      <div hidden={step !== 0}><ClientPicker label="Expéditeur" hideLabel sender value={sender} onChange={client => selectClient(client, setSender)} onDraftChange={() => setClientDraftDirty(true)} /><FieldError name="sender" /></div>
      <div hidden={step !== 1}><ClientPicker label="Destinataire" hideLabel value={recipient} onChange={client => selectClient(client, setRecipient)} onDraftChange={() => setClientDraftDirty(true)} /><FieldError name="recipient" /></div>
      {step === 2 && <RouteFields value={draft} change={change} options={options} />}
      {step === 3 && <><ParcelTextarea name="description" label="Description du contenu" value={draft.description} onChange={description => change({ description })} /><ImageUploader images={images} onChange={setImages} options={options} onBusy={setUploadBusy} /><FieldError name="image_ids" /><PriceFields value={draft} change={change} /><AutomaticPrice calculation={calculation} /></>}
      {step === 5 && <RegistrationReview sender={sender} recipient={recipient} origin={origin} destination={destination} registration={options.registration_agency?.name} draft={draft} images={images} quote={quote} decision={activeDecision} paid={paymentChoice === "PAID"} disabled={pending} onEdit={goBack} />}
      {step === 4 && <fieldset disabled={pending} className={styles.form}><AutomaticPrice calculation={calculation} showQuote={false} />{quote && <><PriceFinalization quote={quote} decision={decision} change={value => { setDecision(value); }} /><FieldError name="price_action" /><OptionGroup label="Paiement" required value={paymentChoice} onChange={choice => { setPaymentChoice(choice as "UNPAID" | "PAID"); }} options={[{ value: "UNPAID", label: "Non payé", tone: "danger" }, { value: "PAID", label: "Payé — espèces", tone: "success", disabled: !canCollect }]} />{!canCollect && <p className={styles.warning}>Votre agence n’est ni l’origine ni la destination. Enregistrez le colis non payé ; une agence autorisée pourra encaisser ensuite.</p>}<FieldError name="payment_choice" /></>}</fieldset>}
    </div></ValidationProvider>{error && <Popup tone="error" onClose={() => setError("")} messageRef={errorRef}>{error}</Popup>}<div className={local.sticky}><button disabled={step === 0 || pending || uploadBusy} onClick={() => { setReviewed(""); setStep(value => value - 1); setError(""); }}>Précédent</button>{step < 5 ? <button ref={continueRef} className={(step === 0 && !sender) || (step === 1 && !recipient) ? undefined : styles.primary} disabled={pending || uploadBusy || (step >= 3 && (!quote || calculation.pending)) || (step === 4 && !finalValid)} onClick={next}>{reviewed && step < 4 ? "Revenir à la vérification" : "Continuer"}</button> : <button className={styles.primary} disabled={pending || calculation.pending || !finalValid} onClick={() => void submit()}>{pending ? "Enregistrement…" : "Enregistrer et continuer"}</button>}</div></div>{step < 5 && <RegistrationSummary sender={sender} recipient={recipient} origin={origin} destination={destination} mode={draft.delivery_mode} total={/^\d+(?:\.\d{1,2})?$/.test(agreed) ? agreed : undefined} />}</div></>}
  </section>;
}
