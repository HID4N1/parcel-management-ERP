/* eslint-disable @next/next/no-img-element -- Private authenticated images must bypass the public image optimizer. */
import type { ReactNode } from "react";
import type { Client } from "@/services/clients.service";
import type { ParcelImage, ParcelInput, PriceDecision, Quote } from "@/services/parcels.service";
import { agreedAmount } from "@/lib/parcel-pricing";
import { amount, delivery, QuoteDetails } from "./shared";
import local from "./parcels.module.css";

function Section({ title, onEdit, disabled, children }: { title: string; onEdit: () => void; disabled: boolean; children: ReactNode }) {
  return <section className={local.reviewSection}>
    <div className={local.clientHeading}><h3>{title}</h3><button type="button" className={local.textButton} disabled={disabled} aria-label={`Modifier : ${title}`} onClick={onEdit}>Modifier</button></div>
    {children}
  </section>;
}

function Person({ client }: { client: Client | null }) {
  if (!client) return null;
  return <div className={local.lines}><strong>{client.first_name} {client.last_name}</strong><span>{client.phone}</span>{client.address && <span>{client.address}</span>}<span>{client.city} {client.country}</span></div>;
}

export function RegistrationReview({ sender, recipient, origin, destination, registration, draft, images, quote, decision, paid, disabled, onEdit }: { sender: Client | null; recipient: Client | null; origin?: string; destination?: string; registration?: string; draft: ParcelInput; images: ParcelImage[]; quote: Quote | null; decision: PriceDecision; paid: boolean; disabled: boolean; onEdit: (step: number) => void }) {
  return <div className={local.review}>
    <p>Aucun colis n’a encore été créé. Vérifiez ces informations avant l’enregistrement.</p>
    <div className={local.fieldRow}>
      <Section title="Expéditeur" disabled={disabled} onEdit={() => onEdit(0)}><Person client={sender} /><p>Identité renseignée</p></Section>
      <Section title="Destinataire" disabled={disabled} onEdit={() => onEdit(1)}><Person client={recipient} /></Section>
    </div>
    <Section title="Parcours" disabled={disabled} onEdit={() => onEdit(2)}>
      <dl className={local.summary}>
        <div><dt>Origine</dt><dd>{origin}</dd></div>
        <div><dt>Destination</dt><dd>{destination}</dd></div>
        <div><dt>Enregistrement et emplacement initial</dt><dd>{registration}</dd></div>
        <div><dt>Remise</dt><dd>{delivery(draft.delivery_mode)}{draft.delivery_mode === "HOME_DELIVERY" && <><br />{draft.delivery_address}<br />{draft.delivery_city} {draft.delivery_country}<br />{draft.delivery_phone}</>}</dd></div>
      </dl>
    </Section>
    <Section title="Colis et tarif" disabled={disabled} onEdit={() => onEdit(3)}>
      <p className={local.description}>{draft.description}</p>
      <div className={local.images}>{images.map((image, index) => <figure className={local.image} key={image.id}><img src={image.url} alt={`Photo à enregistrer ${index + 1}`} /></figure>)}</div>
      {quote && <QuoteDetails quote={quote.quote} />}
    </Section>
    {quote && <Section title="Prix et paiement" disabled={disabled} onEdit={() => onEdit(4)}>
      <dl className={local.summary}>
        <div><dt>Prix final</dt><dd className={local.total}>{amount(agreedAmount(quote, decision))}</dd></div>
        <div><dt>Paiement</dt><dd className={paid ? local.paid : local.unpaid}>{paid ? "Payé — espèces" : "Non payé"}</dd></div>
        {decision.action === "MODIFY" && <div><dt>Motif de l’ajustement</dt><dd>{decision.reason}</dd></div>}
      </dl>
    </Section>}
  </div>;
}
