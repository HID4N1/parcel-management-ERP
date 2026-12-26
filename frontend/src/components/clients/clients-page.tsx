"use client";

import { askConfirmation, Popup } from "@/components/ui/popup";
import { useEffect, useRef, useState, type FormEvent, type MouseEvent } from "react";
import { ApiError } from "@/lib/api-client";
import { authService } from "@/services/auth.service";
import { countryName } from "@/lib/countries";
import { CountrySelect } from "@/components/admin/country-select";
import { MobileMenuButton } from "@/components/layout/app-shell";
import { clientsService, type Client, type ClientInput, type ClientPage, type ClientSummary } from "@/services/clients.service";
import { TableSkeleton } from "@/components/management/management-state";
import { FilterBar } from "@/components/management/filters";
import styles from "@/components/management/management.module.css";

const empty: ClientInput = { first_name: "", last_name: "", phone: "", identity_number: "", address: "", city: "", country: "" };
const message = (error: unknown) => error instanceof ApiError ? error.message : "Une erreur est survenue. Réessayez.";
function fieldErrors(error: unknown): Record<string, string> {
  if (!(error instanceof ApiError) || !error.details || typeof error.details !== "object") return {};
  return Object.fromEntries(Object.entries(error.details).map(([key, value]) => [key, Array.isArray(value) ? String(value[0]) : String(value)]));
}
function fromClient(client: Client): ClientInput { return { first_name: client.first_name, last_name: client.last_name, phone: client.phone, identity_number: client.identity_number, address: client.address, city: client.city, country: client.country }; }
function clean(input: ClientInput): ClientInput { return { ...input, first_name: input.first_name.trim(), last_name: input.last_name.trim(), phone: input.phone.trim(), identity_number: input.identity_number.trim(), address: input.address.trim(), city: input.city.trim(), country: input.country }; }

export function ClientsPage({ canEdit }: { canEdit: boolean }) {
  const [search, setSearch] = useState(""), [query, setQuery] = useState(""), [page, setPage] = useState(1), [revision, setRevision] = useState(0);
  const [data, setData] = useState<ClientPage | null>(null), [loading, setLoading] = useState(true), [listError, setListError] = useState(""), [notice, setNotice] = useState("");
  const [mode, setMode] = useState<"create" | "detail" | null>(null), [detail, setDetail] = useState<Client | null>(null), [selectedId, setSelectedId] = useState<number | null>(null), [detailLoading, setDetailLoading] = useState(false), [detailError, setDetailError] = useState("");
  const [form, setForm] = useState<ClientInput>(empty), [errors, setErrors] = useState<Record<string, string>>({}), [saveError, setSaveError] = useState(""), [saving, setSaving] = useState(false), [panelNotice, setPanelNotice] = useState("");
  const [duplicates, setDuplicates] = useState<ClientSummary[]>([]), [checkedDraft, setCheckedDraft] = useState("");
  const [locationStatus, setLocationStatus] = useState<"idle" | "loading" | "ready" | "error">("idle"), [locationError, setLocationError] = useState("");
  const previousFocus = useRef<HTMLElement | null>(null), panelRef = useRef<HTMLDivElement>(null), closeRef = useRef<HTMLButtonElement>(null), requestId = useRef(0);
  const latestSearch = useRef("");
  const reload = () => setRevision(value => value + 1);
  const dirty = mode === "create" ? JSON.stringify(canEdit ? form : { ...form, city: "", country: "" }) !== JSON.stringify(empty) : canEdit && !!detail && JSON.stringify(form) !== JSON.stringify(fromClient(detail));
  async function close() {
    if (saving) return;
    if (dirty && !(await askConfirmation("Fermer sans enregistrer vos modifications ?"))) return;
    requestId.current++; setMode(null); setDetail(null); setDuplicates([]);
    requestAnimationFrame(() => previousFocus.current?.focus());
  }

  useEffect(() => {
    let current = true;
    clientsService.list(query, page).then(result => { if (current && latestSearch.current.trim() === query) { setData(result); setListError(""); } }).catch(error => { if (current && latestSearch.current.trim() === query) setListError(message(error)); }).finally(() => { if (current && latestSearch.current.trim() === query) setLoading(false); });
    return () => { current = false; };
  }, [query, page, revision]);
  useEffect(() => {
    const timer = window.setTimeout(() => {
      const value = search.trim();
      if (value !== query) { setLoading(true); setPage(1); setQuery(value); }
    }, 300);
    return () => window.clearTimeout(timer);
  }, [search, query]);
  useEffect(() => { if (mode) closeRef.current?.focus(); }, [mode]);
  useEffect(() => {
    if (!mode) return;
    function key(event: KeyboardEvent) {
      if (event.key === "Escape") { event.preventDefault(); void close(); }
      if (event.key === "Tab") {
        const controls = [...(panelRef.current?.querySelectorAll<HTMLElement>('button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled)') || [])];
        const first = controls[0], last = controls.at(-1);
        if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus(); }
        else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus(); }
      }
    }
    document.addEventListener("keydown", key);
    return () => document.removeEventListener("keydown", key);
  });
  function openCreate(trigger: HTMLElement) {
    previousFocus.current = trigger; setMode("create"); setDetail(null); setSelectedId(null); setForm({ ...empty }); setErrors({}); setSaveError(""); setPanelNotice(""); setDuplicates([]); setCheckedDraft("");
    if (!canEdit) void loadAgencyLocation(++requestId.current);
  }
  async function loadAgencyLocation(current: number) {
    setLocationStatus("loading"); setLocationError("");
    try {
      const { user } = await authService.me();
      if (current !== requestId.current) return;
      if (user.role !== "AGENT" || !user.agency_name) throw new Error("Aucune agence n’est affectée à votre compte.");
      const city = user.agency_city?.trim();
      const country = user.agency_country?.trim().toUpperCase();
      if (!city || !country || countryName(country) === "—") throw new Error("La ville ou le pays de votre agence est manquant. Contactez un administrateur.");
      setForm(value => ({ ...value, city, country }));
      setLocationStatus("ready");
    } catch (error) {
      if (current !== requestId.current) return;
      setLocationError(error instanceof ApiError ? message(error) : error instanceof Error ? error.message : message(error));
      setLocationStatus("error");
    }
  }
  async function openDetail(id: number, trigger: HTMLElement) {
    previousFocus.current = trigger; setMode("detail"); setSelectedId(id); setDetail(null); setDetailLoading(true); setDetailError(""); setSaveError(""); setErrors({}); setPanelNotice(""); setDuplicates([]);
    const current = ++requestId.current;
    try { const result = await clientsService.get(id); if (current === requestId.current) { setDetail(result); setForm(fromClient(result)); } }
    catch (error) { if (current === requestId.current) setDetailError(message(error)); }
    finally { if (current === requestId.current) setDetailLoading(false); }
  }
  function rowClick(event: MouseEvent<HTMLTableRowElement>, client: ClientSummary) {
    if ((event.target as Element).closest("button,a,input,select,textarea")) return;
    const trigger = document.getElementById(`client-name-${client.id}`);
    if (trigger) void openDetail(client.id, trigger);
  }
  function update(field: keyof ClientInput, value: string) { setForm(current => ({ ...current, [field]: value })); setCheckedDraft(""); setDuplicates([]); }
  async function submit(event: FormEvent) {
    event.preventDefault(); if (saving || (mode === "create" && !canEdit && locationStatus !== "ready") || (mode === "detail" && (!canEdit || !detail))) return;
    setErrors({}); setSaveError(""); const input = clean(form); const local: Record<string, string> = {};
    if (!input.first_name) local.first_name = "Prénom obligatoire.";
    if (!input.last_name) local.last_name = "Nom obligatoire.";
    if (!/^\+[1-9]\d[\d\s().-]{5,}$/.test(input.phone)) local.phone = "Saisissez un numéro international, par exemple +212612345678.";
    if (Object.keys(local).length) { setErrors(local); setSaveError("Corrigez les champs indiqués."); requestAnimationFrame(() => panelRef.current?.querySelector<HTMLElement>("[aria-invalid=true]")?.focus()); return; }
    setSaving(true);
    try {
      if (mode === "create") {
        const fingerprint = JSON.stringify(input);
        if (fingerprint !== checkedDraft) {
          const found = await clientsService.duplicates(input);
          setCheckedDraft(fingerprint); setDuplicates(found.results);
          if (found.results.length) return;
        }
        await clientsService.create(canEdit ? input : {
          first_name: input.first_name, last_name: input.last_name, phone: input.phone,
          identity_number: input.identity_number, address: input.address,
        });
        setNotice("Client créé."); closeAfterSave(); reload();
      } else if (detail) {
        const updated = await clientsService.update(detail.id, input);
        setDetail(updated); setForm(fromClient(updated)); setPanelNotice("Modifications enregistrées."); reload();
      }
    } catch (error) { setSaveError(message(error)); setErrors(fieldErrors(error)); requestAnimationFrame(() => panelRef.current?.querySelector<HTMLElement>("[aria-invalid=true]")?.focus()); }
    finally { setSaving(false); }
  }
  function closeAfterSave() { requestId.current++; setMode(null); setDetail(null); setDuplicates([]); requestAnimationFrame(() => previousFocus.current?.focus()); }
  const pages = Math.max(1, Math.ceil((data?.count || 0) / 20));
  return <section className={styles.page} aria-labelledby="clients-title">
    <div className={styles.heading}><MobileMenuButton /><div><h1 id="clients-title">Clients</h1><p>Consultez les coordonnées des clients.</p></div><button className={styles.primary} onClick={event => openCreate(event.currentTarget)}>Ajouter un client</button></div>
    {notice && <Popup tone="success" onClose={() => setNotice("")}>{notice}</Popup>}
    <FilterBar searchLabel="Recherche par nom, téléphone ou identité" search={search} onSearch={value => { latestSearch.current = value; setSearch(value); }} onClear={() => { latestSearch.current = ""; setSearch(""); if (query || page !== 1) { setQuery(""); setPage(1); setLoading(true); } }} />
    {listError && <Popup tone="error" onClose={() => setListError("")} dismissible={!!data} action={<button type="button" onClick={reload}>Réessayer</button>}>{listError}</Popup>}
    {loading && (data ? <p role="status" className={styles.feedback}>Actualisation…</p> : <TableSkeleton columns={["Nom", "Téléphone", "Ville", "Pays"]} label="Chargement des clients" />)}
        {data && (data.results.length ? <div className={styles.tableWrap}><table><thead><tr><th>Nom</th><th>Téléphone</th><th>Ville</th><th>Pays</th></tr></thead><tbody>{data.results.map(client => <tr key={client.id} className={styles.row} onClick={event => rowClick(event, client)}><th scope="row"><button id={`client-name-${client.id}`} className={styles.name} onClick={event => { event.stopPropagation(); void openDetail(client.id, event.currentTarget); }}>{client.first_name} {client.last_name}</button></th><td>{client.phone}</td><td>{client.city || "—"}</td><td>{client.country ? countryName(client.country) : "—"}</td></tr>)}</tbody></table></div> : !loading && <p role="status" className={styles.feedback}>{query ? "Aucun client ne correspond à la recherche." : "Aucun client enregistré. Ajoutez un client pour commencer."}</p>)}
    {data && <nav className={styles.pagination} aria-label="Pagination des clients"><button disabled={loading || page <= 1} onClick={() => { setLoading(true); setPage(value => value - 1); }}>Précédent</button><span>Page {page} sur {pages} · {data.count} client{data.count > 1 ? "s" : ""}</span><button disabled={loading || page >= pages} onClick={() => { setLoading(true); setPage(value => value + 1); }}>Suivant</button></nav>}
    {mode && <div className={styles.backdrop} onMouseDown={event => { if (event.target === event.currentTarget) close(); }}><div ref={panelRef} className={styles.drawer} role="dialog" aria-modal="true" aria-labelledby="client-panel-title"><div className={styles.drawerHead}><h2 id="client-panel-title">{mode === "create" ? "Ajouter un client" : detail ? `${detail.first_name} ${detail.last_name}` : "Détails du client"}</h2><button ref={closeRef} aria-label="Fermer" onClick={close}>×</button></div><div className={styles.body}>
      {detailLoading && <p role="status">Chargement du client…</p>}{detailError && <Popup tone="error" onClose={() => setDetailError("")} action={<button type="button" onClick={() => { if (selectedId) void openDetail(selectedId, previousFocus.current || closeRef.current!); }}>Réessayer</button>}>{detailError}</Popup>}
      {(mode === "create" || detail) && <>{panelNotice && <Popup tone="success" onClose={() => setPanelNotice("")}>{panelNotice}</Popup>}<form id="client-form" className={styles.form} onSubmit={submit} noValidate>
        {([["first_name", "Prénom"], ["last_name", "Nom"], ["phone", "Téléphone"], ["identity_number", "Numéro d’identité (facultatif)"], ["address", "Adresse (facultative)"]] as const).map(([field, label]) => <label key={field}>{label}{field === "address" ? <textarea value={form.address} onChange={event => update("address", event.target.value)} readOnly={mode === "detail" && !canEdit} maxLength={255} aria-invalid={!!errors.address} aria-describedby={errors.address ? "client-address-error" : undefined} /> : <input type={field === "phone" ? "tel" : "text"} value={form[field]} onChange={event => update(field, event.target.value)} readOnly={mode === "detail" && !canEdit} required={field === "first_name" || field === "last_name" || field === "phone"} maxLength={field === "identity_number" ? 100 : field === "phone" ? 30 : 150} placeholder={field === "phone" ? "+212612345678" : undefined} aria-invalid={!!errors[field]} aria-describedby={errors[field] ? `client-${field}-error` : undefined} />}{errors[field] && <span id={`client-${field}-error`} className={styles.error}>{errors[field]}</span>}</label>)}
        {mode === "create" && !canEdit ? <div className={styles.inheritedLocation}><p>Localisation de votre agence</p>{locationStatus === "loading" && <p role="status">Chargement de la localisation…</p>}{locationStatus === "error" && <Popup tone="error" dismissible={false} action={<button type="button" onClick={() => void loadAgencyLocation(++requestId.current)}>Réessayer</button>}>{locationError}</Popup>}{locationStatus === "ready" && <dl><div><dt>Ville</dt><dd>{form.city}</dd></div><div><dt>Pays</dt><dd>{countryName(form.country)}</dd></div></dl>}</div> : <><label>Ville (facultative)<input type="text" value={form.city} onChange={event => update("city", event.target.value)} readOnly={!canEdit} maxLength={150} aria-invalid={!!errors.city} aria-describedby={errors.city ? "client-city-error" : undefined} />{errors.city && <span id="client-city-error" className={styles.error}>{errors.city}</span>}</label><label>Pays (facultatif)<CountrySelect value={form.country} onChange={value => update("country", value)} disabled={!canEdit} invalid={!!errors.country} describedBy={errors.country ? "client-country-error" : undefined} />{errors.country && <span id="client-country-error" className={styles.error}>{errors.country}</span>}</label></>}
        {duplicates.length > 0 && mode === "create" && <Popup key={duplicates.map(match => match.id).join()} tone="warning" action={duplicates.map(match => <button type="button" key={match.id} onClick={() => void askConfirmation("Ouvrir ce client et abandonner la saisie actuelle ?", "Ouvrir ce client").then(accepted => { if (accepted) void openDetail(match.id, previousFocus.current || closeRef.current!); })}>{match.first_name} {match.last_name}, {match.phone}</button>)}>Clients potentiellement déjà enregistrés. Vérifiez ces fiches ; si ce client est différent, confirmez la création dans le formulaire.</Popup>}
        {saveError && <Popup tone="error" onClose={() => setSaveError("")}>{saveError}</Popup>}
      </form></>}
    </div>{(mode === "create" || detail) && <div className={styles.footer}><button onClick={close}>{mode === "create" || canEdit ? "Annuler" : "Fermer"}</button>{(mode === "create" || canEdit) && <button className={styles.primary} form="client-form" type="submit" disabled={saving || (mode === "create" && !canEdit && locationStatus !== "ready")}>{saving ? "Enregistrement…" : mode === "create" ? duplicates.length ? "Créer quand même" : "Créer le client" : "Enregistrer les modifications"}</button>}</div>}</div></div>}
  </section>;
}
