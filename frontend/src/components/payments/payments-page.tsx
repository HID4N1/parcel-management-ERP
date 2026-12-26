"use client";

import { useEffect, useRef, useState } from "react";
import { MobileMenuButton } from "@/components/layout/app-shell";
import { FilterBar, SearchFilter } from "@/components/management/filters";
import { StatusBadge, TableSkeleton } from "@/components/management/management-state";
import { amount, date } from "@/components/parcels/shared";
import { Popup } from "@/components/ui/popup";
import { paymentsService, type PaymentPage } from "@/services/payments.service";
import { PaymentPanel } from "./payment-panel";
import styles from "@/components/management/management.module.css";
import local from "./payments.module.css";
import { paymentError } from "./errors";

type Filters = { date_from: string; date_to: string; collector: string; collecting_agency: string };
const emptyFilters: Filters = { date_from: "", date_to: "", collector: "", collecting_agency: "" };
const columns = ["Date d’encaissement", "Numéro de suivi", "Montant", "Agence d’encaissement", "Encaissé par", "Colis annulé"];

export function PaymentsPage({ admin = false }: { admin?: boolean }) {
  const [filters, setFilters] = useState<Filters>(emptyFilters);
  const [search, setSearch] = useState(""), [query, setQuery] = useState("");
  const [page, setPage] = useState(1), [revision, setRevision] = useState(0);
  const [data, setData] = useState<PaymentPage | null>(null);
  const [loading, setLoading] = useState(true), [ready, setReady] = useState(false), [error, setError] = useState("");
  const [selected, setSelected] = useState<number | null>(null);
  const lastFocus = useRef<HTMLElement | null>(null);
  useEffect(() => {
    const frame = requestAnimationFrame(() => {
      const params = new URLSearchParams(window.location.search);
      setSearch(params.get("search") || ""); setQuery(params.get("search") || "");
      setFilters({ date_from: params.get("date_from") || "", date_to: params.get("date_to") || "", collector: params.get("collector") || "", collecting_agency: admin ? params.get("collecting_agency") || "" : "" });
      const initialPage = Number(params.get("page")); setPage(Number.isSafeInteger(initialPage) && initialPage > 0 ? initialPage : 1);
      const id = Number(params.get("payment")); if (Number.isSafeInteger(id) && id > 0) setSelected(id);
      setReady(true);
    });
    return () => cancelAnimationFrame(frame);
  }, [admin]);
  useEffect(() => {
    const timer = setTimeout(() => { if (search !== query) { setQuery(search); setPage(1); } }, 300);
    return () => clearTimeout(timer);
  }, [search, query]);
  useEffect(() => {
    if (!ready) return;
    const controller = new AbortController();
    const params = new URLSearchParams({ page: String(page) });
    if (query) params.set("search", query);
    Object.entries(filters).forEach(([key, value]) => { if (value) params.set(key, value); });
    const url = new URL(window.location.href), detail = url.searchParams.get("payment");
    url.search = params.toString(); if (detail) url.searchParams.set("payment", detail);
    window.history.replaceState(null, "", url);
    Promise.resolve().then(() => { if (!controller.signal.aborted) { setLoading(true); setError(""); } });
    paymentsService.list(params, controller.signal).then(value => { if (!controller.signal.aborted) setData(value); })
      .catch(error => { if (!controller.signal.aborted) setError(paymentError(error)); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [query, filters, page, revision, ready]);
  function filter(key: keyof Filters, value: string) { setFilters(previous => ({ ...previous, [key]: value })); setPage(1); }
  function reset() { setSearch(""); setQuery(""); setFilters(emptyFilters); setPage(1); }
  function open(id: number, trigger: HTMLElement) {
    lastFocus.current = trigger; setSelected(id);
    const url = new URL(window.location.href); url.searchParams.set("payment", String(id)); window.history.replaceState(null, "", url);
  }
  function close() {
    setSelected(null); const url = new URL(window.location.href); url.searchParams.delete("payment"); window.history.replaceState(null, "", url);
    requestAnimationFrame(() => lastFocus.current?.focus());
  }
  const activeCount = Object.values(filters).filter(Boolean).length;
  const pages = Math.max(1, Math.ceil((data?.count || 0) / 20));
  return <section className={styles.page} aria-labelledby="payments-title">
    <div className={styles.heading}><MobileMenuButton /><div><h1 id="payments-title">Paiements</h1><p>{admin ? "Encaissements en espèces du réseau." : "Encaissements en espèces de votre agence."}</p></div></div>
    <dl className={local.summary} aria-label="Synthèse des encaissements filtrés" aria-busy={loading}>
      <div><dt>Total encaissé en MAD</dt><dd>{data ? amount(data.summary.total_collected_mad) : "—"}</dd></div>
      <div><dt>Nombre de paiements</dt><dd>{data ? new Intl.NumberFormat("fr-MA").format(data.summary.payment_count) : "—"}</dd></div>
    </dl>
    <FilterBar searchLabel="Recherche par numéro de suivi" search={search} onSearch={setSearch} activeCount={activeCount} onClear={reset}>
      <label className={local.dateFilter}>Du<input type="date" value={filters.date_from} max={filters.date_to || "9998-12-31"} onChange={event => filter("date_from", event.target.value)} /></label>
      <label className={local.dateFilter}>Au<input type="date" value={filters.date_to} min={filters.date_from} max="9998-12-31" onChange={event => filter("date_to", event.target.value)} /></label>
      <SearchFilter label="Encaissé par" allLabel="Tous les collecteurs" value={filters.collector} options={data?.options.collectors || []} onChange={value => filter("collector", value)} />
      {admin && <SearchFilter label="Agence d’encaissement" allLabel="Toutes les agences" value={filters.collecting_agency} options={data?.options.agencies || []} onChange={value => filter("collecting_agency", value)} />}
    </FilterBar>
    <p className={local.hint}>Dates inclusives, heure de Casablanca. Synthèse calculée sur tous les résultats filtrés.</p>
    {error && <Popup tone="error" dismissible={!!data} onClose={() => setError("")} action={<button onClick={() => setRevision(value => value + 1)}>Réessayer</button>}>{error}</Popup>}
    {loading && (data ? <p role="status">Actualisation…</p> : <TableSkeleton columns={columns} label="Chargement des paiements" />)}
    {data && (data.results.length ? <div className={`${styles.tableWrap} ${local.table}`} aria-busy={loading}><table><thead><tr>{columns.map(column => <th key={column} scope="col" className={column === "Montant" ? local.money : undefined}>{column}</th>)}</tr></thead><tbody>
      {data.results.map(payment => <tr key={payment.id} className={styles.row} onClick={event => {
        if ((event.target as Element).closest("button,a")) return;
        const trigger = document.getElementById(`payment-${payment.id}`); if (trigger) open(payment.id, trigger);
      }}>
        <td className={local.number}><time dateTime={payment.collected_at}>{date(payment.collected_at)}</time></td>
        <th scope="row"><button id={`payment-${payment.id}`} className={`${styles.name} ${local.tracking}`} aria-label={`Ouvrir le paiement du colis ${payment.tracking_number}`} onClick={event => open(payment.id, event.currentTarget)}>{payment.tracking_number}</button></th>
        <td className={local.money}>{amount(payment.amount, payment.currency)}</td>
        <td>{payment.agency_snapshot.name || "—"}</td><td>{payment.collector_name || "—"}</td>
        <td>{payment.parcel_status === "CANCELLED" ? <StatusBadge label="Colis annulé" tone="warning" /> : "—"}</td>
      </tr>)}
    </tbody></table></div> : !loading && <div className={styles.feedback} role="status"><p>{query || activeCount ? "Aucun paiement ne correspond aux filtres." : "Aucun encaissement enregistré."}</p>{(query || activeCount > 0) && <button onClick={reset}>Effacer les filtres</button>}</div>)}
    {data && <nav className={styles.pagination} aria-label="Pagination des paiements"><button disabled={loading || page <= 1} onClick={() => setPage(value => value - 1)}>Précédent</button><span className={local.number}>Page {page} sur {pages} · {data.count} paiements</span><button disabled={loading || page >= pages} onClick={() => setPage(value => value + 1)}>Suivant</button></nav>}
    {selected && <PaymentPanel key={selected} id={selected} admin={admin} close={close} />}
  </section>;
}
