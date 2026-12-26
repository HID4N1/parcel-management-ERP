"use client";

import { Popup } from "@/components/ui/popup";
import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import { clientsService, type Client, type ClientCreateInput, type ClientSummary } from "@/services/clients.service";
import { useAuth } from "@/context/auth-context";
import { errorMessage } from "./shared";
import styles from "@/components/management/management.module.css";
import local from "./parcels.module.css";

export function ClientPicker({ label, value, onChange, onDraftChange, sender = false, disabled = false, hideLabel = false }: { hideLabel?: boolean; label: string; value: Client | null; onChange: (client: Client | null) => void; onDraftChange?: () => void; sender?: boolean; disabled?: boolean }) {
  const { user } = useAuth();
  const id = useId(), request = useRef(0);
  const [search, setSearch] = useState(""), [results, setResults] = useState<ClientSummary[]>([]), [loading, setLoading] = useState(false), [error, setError] = useState(""), [notice, setNotice] = useState("");
  const [creating, setCreating] = useState(true), [pending, setPending] = useState(false), [duplicates, setDuplicates] = useState<ClientSummary[]>([]), [checked, setChecked] = useState("");
  const [draft, setDraft] = useState<ClientCreateInput>({ first_name: "", last_name: "", phone: "", identity_number: "", address: "" });
  useEffect(() => {
    if (value || disabled || creating) return;
    let active = true;
    const timer = setTimeout(() => { setLoading(true); setError(""); clientsService.list(search, 1).then(data => { if (active) setResults(data.results); }).catch(error => { if (active) setError(errorMessage(error)); }).finally(() => { if (active) setLoading(false); }); }, 250);
    return () => { active = false; clearTimeout(timer); };
  }, [search, value, disabled, creating]);
  function switchMode() { setCreating(current => !current); setLoading(creating); setError(""); }
  async function select(client: ClientSummary) {
    const current = ++request.current;
    setPending(true); setError("");
    try { const full = await clientsService.get(client.id); if (request.current === current) { onChange(full); setCreating(false); } }
    catch (error) { setError(errorMessage(error)); }
    finally { if (request.current === current) setPending(false); }
  }
  async function create(event: FormEvent) {
    event.preventDefault(); if (pending) return;
    setPending(true); setError("");
    try {
      const signature = JSON.stringify(draft);
      if (signature !== checked) {
        const found = await clientsService.duplicates({ ...draft, city: user?.agency_city || "", country: user?.agency_country || "" });
        setChecked(signature); setDuplicates(found.results);
        if (found.results.length) return;
      }
      const created = await clientsService.create(draft);
      onChange(created); setCreating(false); setNotice("Client créé et conservé dans le répertoire, même si le colis n’est pas enregistré.");
    } catch (error) { setError(errorMessage(error)); }
    finally { setPending(false); }
  }
  return <section className={local.client} aria-labelledby={`${id}-title`}><div className={local.clientHeading}><h3 id={`${id}-title`} className={hideLabel ? local.srOnly : undefined}>{label}</h3>{!value && !disabled && <div className={local.modes} role="group" aria-label={`Choix du client : ${label}`}>{[true, false].map(mode => <button key={String(mode)} type="button" aria-pressed={creating === mode} disabled={pending} onClick={() => { if (creating !== mode) switchMode(); }}>{mode ? "Nouveau client" : "Client existant"}</button>)}</div>}</div>
    {notice && <Popup tone="success" onClose={() => setNotice("")}>{notice}</Popup>}
    {value ? <><div className={local.selected}><strong>{value.first_name} {value.last_name}</strong><p>{value.phone}</p><p>{value.address || "Adresse non renseignée"} · {value.city} {value.country}</p><p>Identité : {value.identity_number ? "renseignée" : "non renseignée"}</p></div>{sender && !value.identity_number?.trim() && <Popup key={value.id} tone="error">L’identité de cet expéditeur est manquante. Un Admin doit mettre à jour sa fiche avant l’enregistrement du colis.</Popup>}{!disabled && <button type="button" className={local.start} disabled={pending} onClick={() => { setCreating(true); setError(""); setNotice(""); onChange(null); }}>Changer {label.toLowerCase()}</button>}</> : !creating && <>
      <label>Rechercher {label.toLowerCase()}<input type="search" value={search} onChange={event => setSearch(event.target.value)} placeholder="Nom, téléphone ou identité" disabled={pending} /></label>
      {loading && <p role="status">Recherche…</p>}
      {!loading && !results.length && !error && <p role="status">Aucun client trouvé.</p>}
      <ul className={local.results}>{results.map(client => <li key={client.id}><button type="button" disabled={pending} onClick={() => void select(client)}><strong>{client.first_name} {client.last_name}</strong><span>{client.phone}</span><span>{client.city}</span></button></li>)}</ul>
    </>}
    {creating && !value && <form className={styles.form} onSubmit={create}>
      <p>Ce client sera enregistré immédiatement dans le répertoire.{user?.role === "AGENT" && <> Ville et pays proviennent de votre agence : {user.agency_city} · {user.agency_country}.</>}</p>
      <div className={local.fieldRow}>{([['first_name', 'Prénom'], ['last_name', 'Nom'], ['phone', 'Téléphone international'], ['identity_number', sender ? 'Numéro d’identité obligatoire' : 'Numéro d’identité (facultatif)'], ['address', 'Adresse (facultative)']] as const).map(([field, title]) => <label key={field} className={field === "address" ? local.wide : undefined}>{title}<input value={draft[field]} autoComplete="off" placeholder={field === "phone" ? "+212612345678" : undefined} type={field === "phone" ? "tel" : "text"} required={['first_name', 'last_name', 'phone'].includes(field) || field === 'identity_number' && sender} maxLength={field === 'phone' ? 30 : field === 'identity_number' ? 100 : field === 'address' ? 255 : 150} onChange={event => { setDraft(draft => ({ ...draft, [field]: event.target.value })); setDuplicates([]); onDraftChange?.(); }} /></label>)}</div>
      {duplicates.length > 0 && <Popup key={duplicates.map(client => client.id).join()} tone="warning" action={duplicates.map(client => <button type="button" key={client.id} disabled={pending} onClick={() => void select(client)}>{client.first_name} {client.last_name}, {client.phone}</button>)}>Clients similaires pour {label.toLowerCase()} : sélectionnez une fiche, ou utilisez « Créer ce client distinct » dans le formulaire.</Popup>}
      <button type="submit" className={`${styles.primary} ${local.start}`} disabled={pending}>{pending ? "Enregistrement…" : duplicates.length ? "Créer ce client distinct" : "Créer et sélectionner"}</button>
    </form>}
    {pending && <p role="status">Traitement du client…</p>}{error && <Popup tone="error" onClose={() => setError("")} action={!creating && <button type="button" onClick={() => { setSearch(value => value + " "); setError(""); }}>Réessayer</button>}>{error}</Popup>}
  </section>;
}
