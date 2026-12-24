"use client";

import { useCallback, useEffect, useRef, useState, type FormEvent, type MouseEvent } from "react";
import { ApiError } from "@/lib/api-client";
import { MobileMenuButton } from "@/components/layout/app-shell";
import { StatusBadge, TableSkeleton } from "@/components/management/management-state";
import styles from "@/components/management/management.module.css";
import { vehiclesService, type Vehicle, type VehicleFilters, type VehiclePage } from "@/services/vehicles.service";

const initialFilters: VehicleFilters = { search: "", is_active: "", page: 1 };
const message = (error: unknown) => error instanceof ApiError ? error.message : "Une erreur est survenue. Réessayez.";
function fieldError(error: unknown) {
  if (!(error instanceof ApiError) || !error.details || typeof error.details !== "object") return "";
  const value = (error.details as Record<string, unknown>).registration_number;
  return Array.isArray(value) ? String(value[0]) : value ? String(value) : "";
}
function trapTab(event: KeyboardEvent, dialog: HTMLDivElement | null) {
  const controls = [...(dialog?.querySelectorAll<HTMLElement>('button:not(:disabled), input:not(:disabled), select:not(:disabled)') ?? [])];
  const first = controls[0], last = controls[controls.length - 1];
  if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus(); }
  else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus(); }
}

export function VehiclesPage() {
  const [filters, setFilters] = useState(initialFilters);
  const [search, setSearch] = useState("");
  const [data, setData] = useState<VehiclePage | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [revision, setRevision] = useState(0);
  const [mode, setMode] = useState<"create" | "detail" | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<Vehicle | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState("");
  const [registration, setRegistration] = useState("");
  const [registrationError, setRegistrationError] = useState("");
  const [formError, setFormError] = useState("");
  const [panelNotice, setPanelNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [activationBusy, setActivationBusy] = useState(false);
  const [activationError, setActivationError] = useState("");
  const [confirming, setConfirming] = useState(false);
  const panelRef = useRef<HTMLDivElement>(null);
  const confirmRef = useRef<HTMLDivElement>(null);
  const closeRef = useRef<HTMLButtonElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const activationRef = useRef<HTMLButtonElement>(null);
  const confirmCancelRef = useRef<HTMLButtonElement>(null);
  const previousFocus = useRef<HTMLElement | null>(null);
  const detailRequest = useRef(0);
  const latestSearch = useRef("");

  useEffect(() => {
    let current = true;
    vehiclesService.list(filters).then(result => { if (current && latestSearch.current.trim() === filters.search) { setData(result); setError(""); } })
      .catch(err => { if (current && latestSearch.current.trim() === filters.search) setError(message(err)); })
      .finally(() => { if (current && latestSearch.current.trim() === filters.search) setLoading(false); });
    return () => { current = false; };
  }, [filters, revision]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      const value = search.trim();
      setFilters(current => current.search === value ? current : { ...current, search: value, page: 1 });
      if (search.trim() !== filters.search) setLoading(true);
    }, 300);
    return () => window.clearTimeout(timer);
  }, [search, filters.search]);

  const dirty = mode === "create" ? !!registration : mode === "detail" && !!detail && registration !== detail.registration_number;
  const reload = useCallback(() => { setLoading(true); setRevision(value => value + 1); }, []);

  useEffect(() => {
    if (!dirty) return;
    function beforeUnload(event: BeforeUnloadEvent) { event.preventDefault(); event.returnValue = ""; }
    function linkClick(event: MouseEvent | globalThis.MouseEvent) {
      const target = event.target;
      if (!(target instanceof Element)) return;
      const link = target.closest("a[href]") as HTMLAnchorElement | null;
      if (link && link.origin === location.origin && !window.confirm("Quitter sans enregistrer vos modifications ?")) event.preventDefault();
    }
    window.addEventListener("beforeunload", beforeUnload);
    document.addEventListener("click", linkClick, true);
    return () => { window.removeEventListener("beforeunload", beforeUnload); document.removeEventListener("click", linkClick, true); };
  }, [dirty]);

  function closePanel() {
    if (busy || activationBusy) return;
    if (dirty && !window.confirm("Fermer sans enregistrer vos modifications ?")) return;
    detailRequest.current += 1;
    setMode(null); setSelectedId(null); setDetail(null); setConfirming(false);
    requestAnimationFrame(() => previousFocus.current?.focus());
  }
  function closeConfirmation() {
    setConfirming(false); setActivationError("");
    requestAnimationFrame(() => activationRef.current?.focus());
  }
  useEffect(() => { if (mode) closeRef.current?.focus(); }, [mode]);
  useEffect(() => { if (confirming) confirmCancelRef.current?.focus(); }, [confirming]);
  useEffect(() => {
    if (!mode) return;
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        event.preventDefault();
        if (confirming && !activationBusy) closeConfirmation();
        else if (!confirming) closePanel();
      } else if (event.key === "Tab") trapTab(event, confirming ? confirmRef.current : panelRef.current);
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  });

  function openCreate(trigger: HTMLElement) {
    previousFocus.current = trigger;
    setMode("create"); setSelectedId(null); setDetail(null); setRegistration("");
    setRegistrationError(""); setFormError(""); setPanelNotice(""); setActivationError("");
  }
  async function loadDetail(id: number) {
    const requestId = ++detailRequest.current;
    setDetailLoading(true); setDetailError("");
    try {
      const result = await vehiclesService.get(id);
      if (detailRequest.current !== requestId) return;
      setDetail(result); setRegistration(result.registration_number);
    } catch (err) { if (detailRequest.current === requestId) setDetailError(message(err)); }
    finally { if (detailRequest.current === requestId) setDetailLoading(false); }
  }
  function openDetail(id: number, trigger: HTMLElement) {
    previousFocus.current = trigger;
    setMode("detail"); setSelectedId(id); setDetail(null); setRegistration("");
    setRegistrationError(""); setFormError(""); setPanelNotice(""); setActivationError("");
    void loadDetail(id);
  }
  function rowClick(event: MouseEvent<HTMLTableRowElement>, vehicle: Vehicle) {
    if ((event.target as Element).closest("button, a, input, select")) return;
    const trigger = document.getElementById(`vehicle-name-${vehicle.id}`);
    if (trigger) openDetail(vehicle.id, trigger);
  }
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!mode || busy || (mode === "detail" && !detail)) return;
    const value = registration.trim().toUpperCase();
    setRegistrationError(""); setFormError("");
    if (!value) { setRegistrationError("Renseignez une immatriculation."); inputRef.current?.focus(); return; }
    setBusy(true);
    try {
      if (mode === "create") {
        await vehiclesService.create(value);
        setNotice("Véhicule créé."); setMode(null);
        requestAnimationFrame(() => previousFocus.current?.focus());
      } else if (detail) {
        const updated = await vehiclesService.update(detail.id, value);
        setDetail(updated); setRegistration(updated.registration_number);
        setPanelNotice("Modifications enregistrées.");
      }
      reload();
    } catch (err) {
      setRegistrationError(fieldError(err)); setFormError(message(err));
      requestAnimationFrame(() => (fieldError(err) ? inputRef.current : panelRef.current?.querySelector<HTMLElement>("[role=alert]"))?.focus());
    } finally { setBusy(false); }
  }
  async function setActive(active: boolean) {
    if (!detail || activationBusy) return;
    setActivationBusy(true); setActivationError("");
    try {
      const updated = await vehiclesService.setActive(detail.id, active);
      setDetail(updated);
      setPanelNotice(active ? "Véhicule réactivé. Les modifications non enregistrées sont conservées." : "Véhicule désactivé. Les modifications non enregistrées sont conservées.");
      setConfirming(false); reload();
      requestAnimationFrame(() => activationRef.current?.focus());
    } catch (err) { setActivationError(message(err)); }
    finally { setActivationBusy(false); }
  }

  const totalPages = data ? Math.max(1, Math.ceil(data.count / 20)) : 1;
  return <section className={styles.page} aria-labelledby="page-title">
    <div className={styles.heading}><MobileMenuButton /><div><h1 id="page-title">Véhicules</h1><p>Gérez les immatriculations et la disponibilité des véhicules.</p></div><button className={styles.primary} onClick={event => openCreate(event.currentTarget)}>Ajouter un véhicule</button></div>
    {notice && <p className={styles.notice} role="status">{notice}</p>}
    <div className={styles.filters}>
      <label>Rechercher une immatriculation<input type="search" value={search} onChange={event => { latestSearch.current = event.target.value; setSearch(event.target.value); }} /></label>
      <label>Statut<select value={filters.is_active} onChange={event => { setLoading(true); setFilters(current => ({ ...current, is_active: event.target.value, page: 1 })); }}><option value="">Tous</option><option value="true">Actifs</option><option value="false">Inactifs</option></select></label>
      {(search || filters.is_active) && <button type="button" onClick={() => { latestSearch.current = ""; setSearch(""); setLoading(true); setFilters(initialFilters); }}>Effacer les filtres</button>}
    </div>
    {error && <div className={styles.feedback} role="alert">{error} <button onClick={reload}>Réessayer</button></div>}
    {loading && (data ? <p className={styles.feedback} role="status">Actualisation…</p> : <TableSkeleton columns={["Immatriculation", "Statut"]} label="Chargement des véhicules" />)}
    {data && (data.results.length ? <div className={`${styles.tableWrap} ${styles.vehicleTable}`}><table><thead><tr><th scope="col">Immatriculation</th><th scope="col">Statut</th></tr></thead><tbody>{data.results.map(vehicle => <tr key={vehicle.id} className={styles.selectableRow} onClick={event => rowClick(event, vehicle)}><th scope="row"><button id={`vehicle-name-${vehicle.id}`} className={styles.nameButton} onClick={event => { event.stopPropagation(); openDetail(vehicle.id, event.currentTarget); }}>{vehicle.registration_number}</button></th><td><StatusBadge label={vehicle.is_active ? "Actif" : "Inactif"} tone={vehicle.is_active ? "active" : "neutral"} /></td></tr>)}</tbody></table></div> : !loading && <div className={styles.feedback} role="status">{filters.search || filters.is_active ? <>Aucun véhicule ne correspond aux filtres. <button onClick={() => { latestSearch.current = ""; setSearch(""); setFilters(initialFilters); setLoading(true); }}>Effacer les filtres</button></> : <>Aucun véhicule disponible. <button onClick={event => openCreate(event.currentTarget)}>Ajouter un véhicule</button></>}</div>)}
    {data && <nav className={styles.pagination} aria-label="Pagination des véhicules"><button disabled={loading || filters.page <= 1} onClick={() => { setLoading(true); setFilters(current => ({ ...current, page: current.page - 1 })); }}>Précédent</button><span>Page {filters.page} sur {totalPages} · {data.count} véhicule{data.count > 1 ? "s" : ""}</span><button disabled={loading || filters.page >= totalPages} onClick={() => { setLoading(true); setFilters(current => ({ ...current, page: current.page + 1 })); }}>Suivant</button></nav>}
    {mode && <div className={styles.backdrop} onMouseDown={event => { if (event.target === event.currentTarget) closePanel(); }}><div ref={panelRef} className={styles.drawer} role="dialog" aria-modal="true" aria-labelledby="vehicle-drawer-title">
      <div className={styles.drawerHead}><h2 id="vehicle-drawer-title">{mode === "create" ? "Créer un véhicule" : detail?.registration_number || "Détails du véhicule"}</h2><button ref={closeRef} type="button" onClick={closePanel} disabled={busy || activationBusy} aria-label="Fermer">×</button></div>
      {detailLoading && <p className={styles.feedback} role="status">Chargement du véhicule…</p>}
      {detailError && <div className={styles.feedback} role="alert">{detailError} {selectedId && <button onClick={() => void loadDetail(selectedId)}>Réessayer</button>}</div>}
      {(mode === "create" || detail) && <>
        {panelNotice && <p className={styles.notice} role="status">{panelNotice}</p>}
        <form id="vehicle-form" className={styles.drawerForm} onSubmit={submit} noValidate><label htmlFor="vehicle-registration">Immatriculation<input ref={inputRef} id="vehicle-registration" value={registration} onChange={event => setRegistration(event.target.value)} maxLength={100} required autoComplete="off" aria-invalid={!!registrationError} aria-describedby={registrationError ? "vehicle-registration-error" : undefined} /></label>{registrationError && <small id="vehicle-registration-error" className={styles.fieldError}>{registrationError}</small>}{formError && <p className={styles.fieldError} role="alert" tabIndex={-1}>{formError}</p>}</form>
        {mode === "detail" && detail && <div className={styles.activationSection}><p>Statut : {detail.is_active ? "Actif" : "Inactif"}</p>{activationError && <p className={styles.fieldError} role="alert">{activationError}</p>}<button ref={activationRef} type="button" className={detail.is_active ? styles.danger : undefined} disabled={busy || activationBusy} onClick={() => { if (detail.is_active) { setActivationError(""); setConfirming(true); } else void setActive(true); }}>{activationBusy ? "Mise à jour…" : detail.is_active ? "Désactiver le véhicule" : "Réactiver le véhicule"}</button></div>}
        <div className={styles.formActions}><button type="button" onClick={closePanel} disabled={busy || activationBusy}>Annuler</button><button type="submit" form="vehicle-form" className={styles.primary} disabled={busy || activationBusy}>{busy ? "Enregistrement…" : mode === "create" ? "Créer le véhicule" : "Enregistrer les modifications"}</button></div>
      </>}
    </div></div>}
    {confirming && detail && <div className={styles.confirmBackdrop}><div ref={confirmRef} className={styles.confirm} role="alertdialog" aria-modal="true" aria-labelledby="vehicle-confirm-title" aria-describedby="vehicle-confirm-description"><h2 id="vehicle-confirm-title">Désactiver {detail.registration_number} ?</h2><p id="vehicle-confirm-description">Ce véhicule ne sera plus actif. Ses références historiques seront conservées.</p>{activationError && <p className={styles.fieldError} role="alert">{activationError}</p>}<div className={styles.formActions}><button ref={confirmCancelRef} onClick={closeConfirmation} disabled={activationBusy}>Annuler</button><button className={styles.danger} onClick={() => void setActive(false)} disabled={activationBusy}>{activationBusy ? "Désactivation…" : "Confirmer la désactivation"}</button></div></div></div>}
  </section>;
}
