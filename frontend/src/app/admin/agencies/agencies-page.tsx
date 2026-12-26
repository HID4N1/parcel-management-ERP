"use client";

import { askConfirmation, Popup } from "@/components/ui/popup";
import { useCallback, useEffect, useRef, useState, type FormEvent, type MouseEvent } from "react";
import { ApiError } from "@/lib/api-client";
import { countryName } from "@/lib/countries";
import { CountrySelect } from "@/components/admin/country-select";
import { MobileMenuButton } from "@/components/layout/app-shell";
import { agenciesService, type Agency, type AgencyFilters, type AgencyInput, type AgencyPage } from "@/services/agencies.service";
import { StatusBadge, TableSkeleton } from "@/components/management/management-state";
import { ChoiceFilter, FilterBar } from "@/components/management/filters";
import styles from "@/components/management/management.module.css";

type AgencyForm = Omit<AgencyInput, "lat" | "long"> & { lat: string; long: string };
const emptyForm: AgencyForm = { country: "", city: "", address: "", phone: "", is_hub: false, is_partner: false, lat: "", long: "" };
const initialFilters: AgencyFilters = { search: "", is_partner: "", page: 1 };
const message = (error: unknown) => error instanceof ApiError ? error.message : "Une erreur est survenue. Réessayez.";
const formFromAgency = (agency: Agency): AgencyForm => ({
  country: agency.country, city: agency.city, address: agency.address, phone: agency.phone,
  is_hub: agency.is_hub, is_partner: agency.is_partner, lat: agency.lat ?? "", long: agency.long ?? "",
});

function fieldErrors(error: unknown): Record<string, string> {
  if (!(error instanceof ApiError) || !error.details || typeof error.details !== "object") return {};
  return Object.fromEntries(Object.entries(error.details).map(([key, value]) => [key, Array.isArray(value) ? String(value[0]) : String(value)]));
}

function coordinateErrors(lat: string, long: string): Record<string, string> {
  const errors: Record<string, string> = {};
  if (Boolean(lat) !== Boolean(long)) {
    errors.lat = "Renseignez les deux coordonnées ou laissez les deux vides.";
    errors.long = errors.lat;
    return errors;
  }
  for (const [field, value, minimum, maximum] of [["lat", lat, -90, 90], ["long", long, -180, 180]] as const) {
    if (value && (!/^-?(?:\d+(?:\.\d*)?|\.\d+)$/.test(value) || Number(value) < minimum || Number(value) > maximum)) {
      errors[field] = `Entrez un nombre entre ${minimum} et ${maximum}.`;
    }
  }
  return errors;
}

export function AgenciesPage() {
  const [filters, setFilters] = useState(initialFilters);
  const [search, setSearch] = useState("");
  const [data, setData] = useState<AgencyPage | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [revision, setRevision] = useState(0);
  const [panelMode, setPanelMode] = useState<"create" | "detail" | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<Agency | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState("");
  const [form, setForm] = useState<AgencyForm>(emptyForm);
  const [formError, setFormError] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [activationBusy, setActivationBusy] = useState(false);
  const [activationError, setActivationError] = useState("");
  const [panelNotice, setPanelNotice] = useState("");
  const closeRef = useRef<HTMLButtonElement>(null);
  const confirmCancelRef = useRef<HTMLButtonElement>(null);
  const activationRef = useRef<HTMLButtonElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);
  const confirmRef = useRef<HTMLDivElement>(null);
  const previousFocus = useRef<HTMLElement | null>(null);
  const detailRequest = useRef(0);
  const latestSearch = useRef("");

  useEffect(() => {
    let current = true;
    agenciesService.list(filters).then(result => { if (current && latestSearch.current.trim() === filters.search) { setData(result); setError(""); } })
      .catch(err => { if (current && latestSearch.current.trim() === filters.search) setError(message(err)); })
      .finally(() => { if (current && latestSearch.current.trim() === filters.search) setLoading(false); });
    return () => { current = false; };
  }, [filters, revision]);
  useEffect(() => {
    const timer = window.setTimeout(() => {
      const value = search.trim();
      if (value !== filters.search) { setLoading(true); setFilters(current => ({ ...current, search: value, page: 1 })); }
    }, 300);
    return () => window.clearTimeout(timer);
  }, [search, filters.search]);

  const reload = useCallback(() => { setLoading(true); setRevision(value => value + 1); }, []);
  const dirty = panelMode === "create"
    ? Boolean(form.city || form.country || form.address || form.phone || form.lat || form.long || form.is_hub || form.is_partner)
    : panelMode === "detail" && detail ? (
      form.city !== detail.city || form.country !== detail.country
      || form.address !== detail.address || form.phone !== detail.phone || form.is_hub !== detail.is_hub || form.is_partner !== detail.is_partner
      || form.lat !== (detail.lat ?? "") || form.long !== (detail.long ?? "")
    ) : false;

  async function closePanel() {
    if (busy || activationBusy) return;
    if (dirty && !(await askConfirmation("Fermer sans enregistrer vos modifications ?"))) return;
    detailRequest.current += 1;
    setPanelMode(null); setSelectedId(null); setDetail(null); setConfirming(false);
    requestAnimationFrame(() => previousFocus.current?.focus());
  }

  function closeConfirmation() {
    setConfirming(false); setActivationError("");
    requestAnimationFrame(() => activationRef.current?.focus());
  }

  useEffect(() => { if (panelMode) closeRef.current?.focus(); }, [panelMode]);
  useEffect(() => { if (confirming) confirmCancelRef.current?.focus(); }, [confirming]);
  useEffect(() => {
    if (!panelMode) return;
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        event.preventDefault();
        if (confirming && !activationBusy) closeConfirmation();
        else if (!confirming) closePanel();
      }
      if (event.key === "Tab") {
        const activeDialog = confirming ? confirmRef.current : panelRef.current;
        const focusable = [...(activeDialog?.querySelectorAll<HTMLElement>('button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled)') ?? [])];
        const first = focusable[0], last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus(); }
        else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus(); }
      }
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  });

  function changeFilters(patch: Partial<AgencyFilters>) {
    setLoading(true);
    setFilters(current => ({ ...current, ...patch, page: 1 }));
  }

  function openCreate(trigger: HTMLElement) {
    previousFocus.current = trigger;
    setPanelMode("create"); setSelectedId(null); setDetail(null); setForm({ ...emptyForm });
    setFormError(""); setErrors({}); setPanelNotice(""); setDetailError("");
  }

  async function loadDetail(id: number) {
    const requestId = ++detailRequest.current;
    setDetailLoading(true); setDetailError("");
    try {
      const result = await agenciesService.get(id);
      if (detailRequest.current !== requestId) return;
      setDetail(result); setForm(formFromAgency(result));
    } catch (err) { if (detailRequest.current === requestId) setDetailError(message(err)); }
    finally { if (detailRequest.current === requestId) setDetailLoading(false); }
  }

  function openDetail(id: number, trigger: HTMLElement) {
    previousFocus.current = trigger;
    setPanelMode("detail"); setSelectedId(id); setDetail(null); setForm({ ...emptyForm });
    setFormError(""); setErrors({}); setPanelNotice(""); setActivationError("");
    void loadDetail(id);
  }

  function rowClick(event: MouseEvent<HTMLTableRowElement>, agency: Agency) {
    if ((event.target as Element).closest("button, a, input, select, textarea")) return;
    const trigger = document.getElementById(`agency-name-${agency.id}`);
    if (trigger) openDetail(agency.id, trigger);
  }

  function showErrors(next: Record<string, string>, summary: string) {
    setErrors(next); setFormError(summary);
    requestAnimationFrame(() => panelRef.current?.querySelector<HTMLElement>("[aria-invalid=true]")?.focus());
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!panelMode || busy || (panelMode === "detail" && !detail)) return;
    setFormError(""); setErrors({});
    const country = form.country;
    const required: Record<string, string> = {};
    if (!form.city.trim()) required.city = "Renseignez une ville.";
    if (!country) required.country = "Sélectionnez un pays dans la liste.";
    if (!form.address.trim()) required.address = "Renseignez une adresse.";
    if (!form.phone.trim()) required.phone = "Renseignez un téléphone.";
    if (Object.keys(required).length) { showErrors(required, "Corrigez les champs indiqués."); return; }
    const lat = form.lat.trim(), long = form.long.trim();
    const coordinates = coordinateErrors(lat, long);
    if (Object.keys(coordinates).length) { showErrors(coordinates, "Corrigez les coordonnées."); return; }
    const input: AgencyInput = {
      city: form.city.trim(), country, address: form.address.trim(), phone: form.phone.trim(), is_hub: form.is_hub, is_partner: form.is_partner,
      lat: lat || null, long: long || null,
    };
    setBusy(true);
    try {
      if (panelMode === "create") {
        await agenciesService.create(input);
        setNotice("Agence créée.");
        setPanelMode(null); requestAnimationFrame(() => previousFocus.current?.focus());
      } else if (detail) {
        const updated = await agenciesService.update(detail.id, input);
        setDetail(updated); setForm(formFromAgency(updated));
        setPanelNotice("Modifications enregistrées.");
      }
      reload();
    } catch (err) { showErrors(fieldErrors(err), message(err)); }
    finally { setBusy(false); }
  }

  async function setActive(active: boolean) {
    if (!detail || activationBusy) return;
    setActivationBusy(true); setActivationError("");
    try {
      const updated = await agenciesService.setActive(detail.id, active);
      setDetail(updated);
      setPanelNotice(active ? "Agence réactivée. Les modifications non enregistrées sont conservées." : "Agence désactivée. L’accès des agents est suspendu. Les modifications non enregistrées sont conservées.");
      setConfirming(false); reload();
      requestAnimationFrame(() => activationRef.current?.focus());
    } catch (err) { setActivationError(message(err)); }
    finally { setActivationBusy(false); }
  }

  const totalPages = data ? Math.max(1, Math.ceil(data.count / 20)) : 1;
  const previewName = form.city.trim()
    ? detail && form.city.trim() === detail.city ? detail.name : `Agence ${form.city.trim()}`
    : "Agence …";

  return <section className={styles.page} aria-labelledby="page-title">
    <div className={styles.heading}><MobileMenuButton /><div><h1 id="page-title">Agences</h1><p>Gérez les agences et leur accès.</p></div><button className={styles.primary} onClick={event => openCreate(event.currentTarget)}>Ajouter une agence</button></div>
    {notice && <Popup tone="success" onClose={() => setNotice("")}>{notice}</Popup>}
    <FilterBar searchLabel="Recherche par nom ou ville" search={search} onSearch={value => { latestSearch.current = value; setSearch(value); }} activeCount={filters.is_partner ? 1 : 0} onClear={() => { latestSearch.current = ""; setSearch(""); changeFilters({ search: "", is_partner: "" }); }}>
      <ChoiceFilter label="Agence partenaire" value={filters.is_partner} onChange={is_partner => changeFilters({ is_partner })} options={[{ value: "", label: "Toutes" }, { value: "true", label: "Oui" }, { value: "false", label: "Non" }]} />
    </FilterBar>
    {error && <Popup tone="error" onClose={() => setError("")} dismissible={!!data} action={<button type="button" onClick={reload}>Réessayer</button>}>{error}</Popup>}
    {loading && (data ? <p className={styles.feedback} role="status">Actualisation…</p> : <TableSkeleton columns={["Nom", "Pays", "Ville", "Téléphone", "Hub", "Agence partenaire", "Statut"]} label="Chargement des agences" />)}
    {data && (data.results.length ? <div className={styles.tableWrap}><table><thead><tr><th>Nom</th><th>Pays</th><th>Ville</th><th>Téléphone</th><th>Hub</th><th>Agence partenaire</th><th>Statut</th></tr></thead><tbody>{data.results.map(agency => <tr key={agency.id} className={styles.selectableRow} onClick={event => rowClick(event, agency)}><th scope="row"><button id={`agency-name-${agency.id}`} className={styles.nameButton} onClick={event => { event.stopPropagation(); openDetail(agency.id, event.currentTarget); }}>{agency.name}</button></th><td>{countryName(agency.country)}</td><td>{agency.city || "—"}</td><td>{agency.phone || "—"}</td><td><StatusBadge label={agency.is_hub ? "Oui" : "Non"} tone={agency.is_hub ? "active" : "danger"} /></td><td><StatusBadge label={agency.is_partner ? "Oui" : "Non"} tone={agency.is_partner ? "active" : "danger"} /></td><td><StatusBadge label={agency.is_active ? "Active" : "Inactive"} tone={agency.is_active ? "active" : "neutral"} /></td></tr>)}</tbody></table></div> : !loading && <p className={styles.feedback} role="status">{(filters.search || filters.is_partner) ? "Aucune agence ne correspond aux filtres." : "Aucune agence disponible."}</p>)}
    {data && <nav className={styles.pagination} aria-label="Pagination des agences"><button disabled={loading || filters.page <= 1} onClick={() => { setLoading(true); setFilters(current => ({ ...current, page: current.page - 1 })); }}>Précédent</button><span>Page {filters.page} sur {totalPages} · {data.count} agence{data.count > 1 ? "s" : ""}</span><button disabled={loading || filters.page >= totalPages} onClick={() => { setLoading(true); setFilters(current => ({ ...current, page: current.page + 1 })); }}>Suivant</button></nav>}

    {panelMode && <div className={styles.backdrop} onMouseDown={event => { if (event.target === event.currentTarget) closePanel(); }}>
      <div ref={panelRef} className={styles.drawer} role="dialog" aria-modal="true" aria-labelledby="drawer-title">
        <div className={styles.drawerHead}><h2 id="drawer-title">{panelMode === "create" ? "Créer une agence" : detail?.name || "Détails de l’agence"}</h2><button ref={closeRef} type="button" onClick={closePanel} disabled={busy || activationBusy} aria-label="Fermer">×</button></div>
        {detailLoading && <p role="status" className={styles.feedback}>Chargement de l’agence…</p>}
        {detailError && <Popup tone="error" onClose={() => setDetailError("")} action={selectedId && <button type="button" onClick={() => void loadDetail(selectedId)}>Réessayer</button>}>{detailError}</Popup>}
        {(panelMode === "create" || detail) && <>
          {panelNotice && <Popup tone="success" onClose={() => setPanelNotice("")}>{panelNotice}</Popup>}
          <form id="agency-form" onSubmit={submit} className={styles.drawerForm} noValidate>
            <label>Ville<input value={form.city} onChange={event => setForm(current => ({ ...current, city: event.target.value }))} maxLength={150} required aria-invalid={!!errors.city} aria-describedby={errors.city ? "agency-city-error" : undefined} />{errors.city && <small id="agency-city-error" className={styles.fieldError}>{errors.city}</small>}</label>
            <div className={styles.namePreview}><span>Nom de l’agence</span><output>{previewName}</output><small>Généré automatiquement à partir de la ville.</small></div>
            <label>Pays<CountrySelect value={form.country} onChange={value => setForm(current => ({ ...current, country: value }))} required invalid={!!errors.country} describedBy={errors.country ? "agency-country-error" : undefined} />{errors.country && <small id="agency-country-error" className={styles.fieldError}>{errors.country}</small>}</label>
            <label>Adresse<textarea value={form.address} onChange={event => setForm(current => ({ ...current, address: event.target.value }))} maxLength={255} required aria-invalid={!!errors.address} aria-describedby={errors.address ? "agency-address-error" : undefined} />{errors.address && <small id="agency-address-error" className={styles.fieldError}>{errors.address}</small>}</label>
            <label>Téléphone<input type="tel" value={form.phone} onChange={event => setForm(current => ({ ...current, phone: event.target.value }))} maxLength={30} placeholder="+212612345678" required aria-invalid={!!errors.phone} aria-describedby={errors.phone ? "agency-phone-error" : undefined} />{errors.phone && <small id="agency-phone-error" className={styles.fieldError}>{errors.phone}</small>}</label>
            <label className={styles.check}><input type="checkbox" checked={form.is_hub} onChange={event => setForm(current => ({ ...current, is_hub: event.target.checked }))} /> Hub</label>
            <label className={styles.check}><input type="checkbox" checked={form.is_partner} onChange={event => setForm(current => ({ ...current, is_partner: event.target.checked }))} /> Agence partenaire</label>
            <div className={styles.coordinates}><label>Latitude (facultatif)<input type="text" inputMode="decimal" value={form.lat} onChange={event => setForm(current => ({ ...current, lat: event.target.value }))} placeholder="-6.123456" aria-invalid={!!errors.lat} aria-describedby={errors.lat ? "agency-lat-error" : undefined} />{errors.lat && <small id="agency-lat-error" className={styles.fieldError}>{errors.lat}</small>}</label><label>Longitude (facultatif)<input type="text" inputMode="decimal" value={form.long} onChange={event => setForm(current => ({ ...current, long: event.target.value }))} placeholder="-7.123456" aria-invalid={!!errors.long} aria-describedby={errors.long ? "agency-long-error" : undefined} />{errors.long && <small id="agency-long-error" className={styles.fieldError}>{errors.long}</small>}</label></div>
            <small>Renseignez les deux coordonnées ou laissez les deux vides. Utilisez un point pour les décimales.</small>
            {formError && <Popup tone="error" onClose={() => setFormError("")}>{formError}</Popup>}
          </form>
          {panelMode === "detail" && detail && <div className={styles.activationSection}><p>Statut : {detail.is_active ? "Active" : "Inactive"}</p>{activationError && <Popup tone="error" onClose={() => setActivationError("")}>{activationError}</Popup>}<button ref={activationRef} type="button" className={detail.is_active ? styles.danger : undefined} disabled={activationBusy || busy} onClick={() => { if (detail.is_active) { setActivationError(""); setConfirming(true); } else void setActive(true); }}>{activationBusy ? "Mise à jour…" : detail.is_active ? "Désactiver l’agence" : "Réactiver l’agence"}</button></div>}
        </>}
        {(panelMode === "create" || detail) && <div className={styles.formActions}><button type="button" onClick={closePanel} disabled={busy || activationBusy}>Annuler</button><button className={styles.primary} disabled={busy || activationBusy} type="submit" form="agency-form">{busy ? "Enregistrement…" : panelMode === "create" ? "Créer l’agence" : "Enregistrer les modifications"}</button></div>}
      </div>
    </div>}
    {confirming && detail && <div className={styles.confirmBackdrop}><div ref={confirmRef} className={styles.confirm} role="alertdialog" aria-modal="true" aria-labelledby="confirm-title" aria-describedby="confirm-description"><h2 id="confirm-title">Désactiver {detail.name} ?</h2><p id="confirm-description">Les agents de cette agence perdront immédiatement l’accès aux API opérationnelles, même avec une session ouverte. Leurs comptes et les références historiques seront conservés.</p><div className={styles.formActions}><button ref={confirmCancelRef} onClick={closeConfirmation} disabled={activationBusy}>Annuler</button><button className={styles.danger} onClick={() => void setActive(false)} disabled={activationBusy}>{activationBusy ? "Désactivation…" : "Confirmer la désactivation"}</button></div></div></div>}
  </section>;
}
