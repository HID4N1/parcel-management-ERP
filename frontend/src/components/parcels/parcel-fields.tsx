"use client";

import { FieldError, useFieldAttributes } from "./validation";
import { OptionGroup } from "./option-group";
import { CountrySelect } from "@/components/admin/country-select";
import local from "./parcels.module.css";
import type { ParcelInput, ParcelOptions } from "@/services/parcels.service";

export function AgencyPicker({ label, value, onChange, options, disabled, field = "destination_agency" }: { field?: string; label: string; value: number; onChange: (id: number) => void; options: ParcelOptions; disabled?: boolean }) {
  const attributes = useFieldAttributes();
  return <label>{label}<select {...attributes(field)} value={value || ""} required disabled={disabled} onChange={event => onChange(Number(event.target.value))}><option value="">Sélectionner une agence</option>{options.agencies.map(agency => <option key={agency.id} value={agency.id}>{agency.name} · {agency.city} ({agency.country})</option>)}</select><FieldError name={field} /></label>;
}

export function RouteFields({ value, change, options, editing = false, disabled = false }: { value: ParcelInput; change: (values: Partial<ParcelInput>) => void; options: ParcelOptions; editing?: boolean; disabled?: boolean }) {
  const attributes = useFieldAttributes();
  return <>
    <div className={editing ? local.stack : local.fieldRow}>{editing ? <p>L’origine et l’agence d’enregistrement sont conservées.</p> : options.is_hub ? <AgencyPicker field="origin_agency" label="Agence d’origine obligatoire" value={value.origin_agency || 0} onChange={origin_agency => change({ origin_agency })} options={options} /> : <label>Origine<input value={options.registration_agency?.name || ""} readOnly /></label>}
    <AgencyPicker label="Agence de destination obligatoire" value={value.destination_agency} onChange={destination_agency => change({ destination_agency })} options={options} disabled={disabled} /></div>
    {!editing && <p className={local.pricingState}>Enregistrement et emplacement initial : {options.registration_agency?.name}.</p>}
    <OptionGroup label="Mode de remise" value={value.delivery_mode} disabled={disabled} onChange={mode => change({ delivery_mode: mode as ParcelInput['delivery_mode'] })} options={[{ value: "PICKUP", label: "Retrait en agence" }, { value: "HOME_DELIVERY", label: "Livraison à domicile" }]} />
    {value.delivery_mode === "HOME_DELIVERY" && <><div className={local.fieldRow}><label className={local.wide}>Adresse de livraison<input {...attributes("delivery_address")} value={value.delivery_address} maxLength={255} required disabled={disabled} onChange={event => change({ delivery_address: event.target.value })} /><FieldError name="delivery_address" /></label><label>Ville de livraison<input {...attributes("delivery_city")} value={value.delivery_city} maxLength={150} required disabled={disabled} onChange={event => change({ delivery_city: event.target.value })} /><FieldError name="delivery_city" /></label><label>Pays de livraison<CountrySelect value={value.delivery_country} required disabled={disabled} invalid={attributes("delivery_country")["aria-invalid"]} describedBy={attributes("delivery_country")["aria-describedby"]} onChange={delivery_country => change({ delivery_country })} /><FieldError name="delivery_country" /></label><label>Téléphone de livraison<input {...attributes("delivery_phone")} type="tel" value={value.delivery_phone} maxLength={30} required disabled={disabled} placeholder="+212612345678" onChange={event => change({ delivery_phone: event.target.value })} /><FieldError name="delivery_phone" /></label></div><p className={local.pricingState}>L’agence de destination assurera la livraison dans un parcours ultérieur.</p></>}
  </>;
}

export function PriceFields({ value, change, disabled = false }: { value: ParcelInput; change: (values: Partial<ParcelInput>) => void; disabled?: boolean }) {
  const attributes = useFieldAttributes();
  return <><OptionGroup label="Type de tarification" value={value.pricing_type} disabled={disabled} onChange={type => change(type === "STANDARD" ? { pricing_type: "STANDARD", actual_weight: "", manual_amount: undefined } : { pricing_type: "FORFAIT", manual_amount: "", actual_weight: undefined })} options={[{ value: "STANDARD", label: "STANDARD", description: "Tarif calculé au poids" }, { value: "FORFAIT", label: "FORFAIT", description: "Un montant final, livraison incluse" }]} />{value.pricing_type === "STANDARD" ? <label>Poids réel (kg)<input {...attributes("actual_weight")} type="number" min="0.001" step="0.001" inputMode="decimal" onKeyDown={event => { if (["e", "E", "+", "-"].includes(event.key)) event.preventDefault(); }} onPaste={event => { if (!/^\d+(?:[.,]\d*)?$/.test(event.clipboardData.getData("text").trim())) event.preventDefault(); }} value={value.actual_weight || ""} required disabled={disabled} onChange={event => change({ actual_weight: event.target.value.replace(",", ".") })} /><FieldError name="actual_weight" /><small>Le poids facturé, l’arrondi et le minimum sont calculés par le serveur.</small></label> : <label>Montant final (MAD)<input {...attributes("manual_amount")} type="text" inputMode="decimal" value={value.manual_amount || ""} required disabled={disabled} onChange={event => change({ manual_amount: event.target.value.replace(",", ".") })} /><FieldError name="manual_amount" /><small>Inclut la livraison à domicile si elle est sélectionnée.</small></label>}</>;
}

export function quoteInput(value: ParcelInput) {
  return { pricing_type: value.pricing_type, delivery_mode: value.delivery_mode, ...(value.pricing_type === "STANDARD" ? { actual_weight: value.actual_weight } : { manual_amount: value.manual_amount }) };
}
