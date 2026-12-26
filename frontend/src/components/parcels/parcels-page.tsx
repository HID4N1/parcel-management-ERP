"use client";

import { Popup } from "@/components/ui/popup";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { MobileMenuButton } from "@/components/layout/app-shell";
import { StatusBadge, TableSkeleton } from "@/components/management/management-state";
import { parcelsService, type ParcelPage } from "@/services/parcels.service";
import { ParcelPanel } from "./parcel-panel";
import { amount, delivery, errorMessage } from "./shared";
import { ChoiceFilter, FilterBar } from "@/components/management/filters";
import styles from "@/components/management/management.module.css";
import local from "./parcels.module.css";

const statuses = [['REGISTERED', 'Enregistré'], ['IN_TRANSIT', 'En transit'], ['RECEIVED', 'Reçu'], ['AVAILABLE', 'Disponible au retrait'], ['OUT_FOR_DELIVERY', 'En livraison'], ['DELIVERED', 'Livré'], ['CANCELLED', 'Annulé']];
export function ParcelsPage({ admin = false }: { admin?: boolean }) {
  const [search, setSearch] = useState(""), [query, setQuery] = useState(""), [payment, setPayment] = useState(""), [status, setStatus] = useState(""), [mode, setMode] = useState(""), [page, setPage] = useState(1), [revision, setRevision] = useState(0);
  const [data, setData] = useState<ParcelPage | null>(null), [loading, setLoading] = useState(true), [error, setError] = useState(""), [selected, setSelected] = useState<number | null>(null), [ready, setReady] = useState(false);
  const lastFocus = useRef<HTMLElement | null>(null);
  useEffect(() => {
    const initial = requestAnimationFrame(() => {
    const params = new URLSearchParams(window.location.search);
    setSearch(params.get("search") || ""); setQuery(params.get("search") || ""); setStatus(params.get("status") || ""); setPayment(params.get("payment") || ""); setMode(params.get("delivery_mode") || ""); setPage(Math.max(1, Number(params.get("page")) || 1));
    const id = Number(params.get("parcel")); if (Number.isInteger(id) && id > 0) setSelected(id);
    setReady(true);
    }); return () => cancelAnimationFrame(initial);
  }, []);
  useEffect(() => { const timer = setTimeout(() => { if (search !== query) { setQuery(search); setPage(1); } }, 300); return () => clearTimeout(timer); }, [search, query]);
  useEffect(() => {
    if (!ready) return;
    const controller = new AbortController();
    const params = new URLSearchParams({ page: String(page) });
    if (query) params.set("search", query); if (payment) params.set("payment", payment); if (status) params.set("status", status); if (mode) params.set("delivery_mode", mode);
    const url = new URL(window.location.href); const detail = url.searchParams.get("parcel"); url.search = params.toString(); if (detail) url.searchParams.set("parcel", detail); window.history.replaceState(null, "", url);
    Promise.resolve().then(() => { if (!controller.signal.aborted) { setLoading(true); setError(""); } });
    parcelsService.list(params, controller.signal).then(data => { if (!controller.signal.aborted) setData(data); }).catch(error => { if (!controller.signal.aborted) setError(errorMessage(error)); }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [query, payment, status, mode, page, revision, ready]);
  function open(id: number, trigger: HTMLElement) { lastFocus.current = trigger; setSelected(id); const url = new URL(window.location.href); url.searchParams.set("parcel", String(id)); window.history.replaceState(null, "", url); }
  function close() { setSelected(null); const url = new URL(window.location.href); url.searchParams.delete("parcel"); window.history.replaceState(null, "", url); requestAnimationFrame(() => lastFocus.current?.focus()); }
  const pages = Math.max(1, Math.ceil((data?.count || 0) / 20));
  return <section className={styles.page} aria-labelledby="parcels-title"><div className={styles.heading}><MobileMenuButton /><div><h1 id="parcels-title">Colis</h1><p>{admin ? "Consultez et gérez les colis du réseau." : "Consultez les colis liés à votre agence."}</p></div>{!admin && <Link className="parcel-create-link" href="/agent/parcels/new">Enregistrer un colis</Link>}</div>
    <FilterBar searchLabel="Recherche par suivi, nom ou téléphone" search={search} onSearch={setSearch} activeCount={[status, payment, mode].filter(Boolean).length} onClear={() => { setSearch(""); setQuery(""); setStatus(""); setPayment(""); setMode(""); setPage(1); }}>
      <ChoiceFilter label="Paiement" value={payment} onChange={value => { setPayment(value); setPage(1); }} options={[{ value: "", label: "Tous" }, { value: "UNPAID", label: "Non payé" }, { value: "PAID", label: "Payé" }]} />
      <ChoiceFilter label="Remise" value={mode} onChange={value => { setMode(value); setPage(1); }} options={[{ value: "", label: "Toutes" }, { value: "PICKUP", label: "Retrait en agence" }, { value: "HOME_DELIVERY", label: "Livraison à domicile" }]} />
      <ChoiceFilter label="Statut" value={status} onChange={value => { setStatus(value); setPage(1); }} options={[{ value: "", label: "Tous" }, ...statuses.map(([value, label]) => ({ value, label }))]} />
    </FilterBar>
    {error && <Popup tone="error" onClose={() => setError("")} dismissible={!!data} action={<button type="button" onClick={() => setRevision(value => value + 1)}>Réessayer</button>}>{error}</Popup>}
    {loading && (data ? <p role="status">Actualisation…</p> : <TableSkeleton columns={["Suivi", "Clients", "Parcours", "Statut", "Remise", "Montant", "Paiement"]} label="Chargement des colis" />)}
    {data && (data.results.length ? <div className={styles.tableWrap}><table><thead><tr>{["Suivi", "Clients", "Parcours", "Statut", "Remise", "Montant", "Paiement"].map(label => <th key={label}>{label}</th>)}</tr></thead><tbody>{data.results.map(parcel => <tr key={parcel.id} className={styles.row} onClick={event => { if ((event.target as Element).closest("button,a")) return; const trigger = document.getElementById(`tracking-${parcel.id}`); if (trigger) open(parcel.id, trigger); }}><th scope="row"><button id={`tracking-${parcel.id}`} className={`${styles.name} ${local.codes}`} onClick={event => open(parcel.id, event.currentTarget)}>{parcel.tracking_number}</button></th><td>{parcel.sender_snapshot.first_name} {parcel.sender_snapshot.last_name}<br />{parcel.recipient_snapshot.first_name} {parcel.recipient_snapshot.last_name}</td><td>{parcel.origin_snapshot.name}<br />{parcel.destination_snapshot.name}</td><td><StatusBadge label={parcel.status_label} tone={parcel.status === "CANCELLED" ? "danger" : "neutral"} /></td><td>{delivery(parcel.delivery_mode)}</td><td>{amount(parcel.total, parcel.currency)}</td><td><StatusBadge label={parcel.paid_at ? "Payé" : "Non payé"} tone={parcel.paid_at ? "active" : "danger"} /></td></tr>)}</tbody></table></div> : !loading && <p role="status" className={styles.feedback}>{query || status || payment || mode ? "Aucun colis ne correspond aux filtres." : "Aucun colis enregistré."}</p>)}
    {data && <nav className={styles.pagination} aria-label="Pagination des colis"><button disabled={loading || page <= 1} onClick={() => setPage(value => value - 1)}>Précédent</button><span>Page {page} sur {pages} · {data.count} colis</span><button disabled={loading || page >= pages} onClick={() => setPage(value => value + 1)}>Suivant</button></nav>}
    {selected && <ParcelPanel key={selected} id={selected} admin={admin} close={close} changed={() => setRevision(value => value + 1)} />}
  </section>;
}
