import { amount, delivery } from "./shared";
import type { Client } from "@/services/clients.service";
import local from "./parcels.module.css";

export const stepTitles = ["Expéditeur", "Destinataire", "Parcours", "Colis et tarif", "Prix et paiement", "Vérification", "Étiquette"];

export function RegistrationSteps({ step, disabled = false, onSelect }: { step: number; disabled?: boolean; onSelect?: (step: number) => void }) {
  return <nav aria-label="Étapes de l’enregistrement" className={local.progress}>
    <p className={local.progressText}>Étape {step + 1} sur {stepTitles.length}</p>
    <div className={local.progressBar} aria-hidden="true">{stepTitles.map((title, index) => <span key={title} data-done={index <= step} />)}</div>
    <ol className={local.stepper}>{stepTitles.map((title, index) => {
      const done = index < step;
      const content = <><span className={local.stepMark} aria-hidden="true">{done ? <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"><path d="m5 12 5 5 9-10" /></svg> : index + 1}</span><span>{title}{done && <span className={local.srOnly}> (terminée)</span>}</span></>;
      return <li key={title} data-state={done ? "done" : index === step ? "current" : "todo"} aria-current={index === step ? "step" : undefined}>
        {done && onSelect ? <button type="button" className={local.stepItem} disabled={disabled} onClick={() => onSelect(index)}>{content}</button> : <span className={local.stepItem}>{content}</span>}
      </li>;
    })}</ol>
  </nav>;
}

export function RegistrationSummary({ sender, recipient, origin, destination, mode, total }: { sender: Client | null; recipient: Client | null; origin?: string; destination?: string; mode: string; total?: string }) {
  const person = (client: Client | null) => client && <>{client.first_name} {client.last_name}<small>{client.phone}</small></>;
  const rows = [
    ["Expéditeur", person(sender)],
    ["Destinataire", person(recipient)],
    ["Origine", origin],
    ["Destination", destination && <>{destination}<small>{delivery(mode)}</small></>],
    ["Prix", total && <strong>{amount(total)}</strong>],
  ] as const;
  return <aside className={local.recap} aria-labelledby="parcel-recap-title">
    <h2 id="parcel-recap-title">Récapitulatif</h2>
    <dl>{rows.map(([label, value]) => <div key={label}><dt>{label}</dt><dd data-empty={!value}>{value || "À compléter"}</dd></div>)}</dl>
  </aside>;
}
