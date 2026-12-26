import { apiRequest } from "@/lib/api-client";
import type { Preview, PreviewInput } from "./pricing.service";
import type { Client } from "./clients.service";

export type AgencySnapshot = { id: number; name: string; city: string; country: string; address: string; phone: string };
export type ParcelOptions = { agencies: (Pick<AgencySnapshot, "id" | "name" | "city" | "country"> & { is_hub: boolean })[]; registration_agency: AgencySnapshot | null; is_hub: boolean; image_max_bytes: number; image_max_count: number };
export type ParcelImage = { id: string; url: string; size: number; content_type: string };
export type PriceDecision = { action: "" | "CONFIRM" | "MODIFY"; amount: string; reason: string };
export type PriceFinalization = { original_amount: string; final_amount: string; adjusted: boolean; action: "CONFIRM" | "MODIFY"; reason: string; actor: number; actor_name: string; at: string };
export type Quote = { quote: Omit<Preview, "draft_applied"> & { settings: Record<string, string>; manual_amount?: string; calculated_amount?: string; override_reason?: string; finalization?: PriceFinalization }; quote_token: string };
export type ParcelInput = PreviewInput & { sender: number; recipient: number; origin_agency?: number; destination_agency: number; delivery_address: string; delivery_city: string; delivery_country: string; delivery_phone: string; description: string; image_ids: string[]; submission_key?: string; quote_token?: string; version?: number; reason?: string; price_action?: "CONFIRM" | "MODIFY"; final_amount?: string; adjustment_reason?: string; payment_choice?: "UNPAID" | "PAID"; expected_total?: string };
export type ParcelSummary = { id: number; tracking_number: string; sender_snapshot: Pick<Client, "first_name" | "last_name" | "phone">; recipient_snapshot: Pick<Client, "first_name" | "last_name" | "phone">; origin_snapshot: AgencySnapshot; destination_snapshot: AgencySnapshot; status: string; status_label: string; delivery_mode: PreviewInput["delivery_mode"]; total: string; currency: string; paid_at: string | null; label_issued_at: string | null; created_at: string };
export type Parcel = ParcelSummary & { sender: number; recipient: number; sender_snapshot: Client; recipient_snapshot: Client; origin_agency: number; destination_agency: number; registration_agency: number; current_agency: number; registration_snapshot: AgencySnapshot; delivery_address: string; delivery_city: string; delivery_country: string; delivery_phone: string; description: string; pricing_type: PreviewInput["pricing_type"]; actual_weight: string | null; billable_weight: string | null; pricing_snapshot: Quote["quote"]; version: number; financial_follow_up: boolean; images: ParcelImage[]; payment: { amount: string; currency: string; agency_snapshot: AgencySnapshot; collector_name: string; collected_at: string } | null; events?: { id: number; kind: string; actor_name: string; reason: string; before: Record<string, unknown>; after: Record<string, unknown>; created_at: string }[]; permissions: { edit: boolean; collect: boolean; cancel: boolean; print: boolean; price_locked: boolean; lock_reason: string } };
export type ParcelPage = { count: number; results: ParcelSummary[]; next: string | null; previous: string | null };
export const parcelsService = {
  options: () => apiRequest<ParcelOptions>("/parcels/options/"),
  list: (params: URLSearchParams, signal?: AbortSignal) => apiRequest<ParcelPage>(`/parcels/?${params}`, { signal }),
  get: (id: number) => apiRequest<Parcel>(`/parcels/${id}/`),
  quote: (body: PreviewInput, signal?: AbortSignal) => apiRequest<Quote>("/parcels/quote/", { method: "POST", body, signal }),
  create: (body: ParcelInput) => apiRequest<Parcel>("/parcels/", { method: "POST", body }),
  update: (id: number, body: ParcelInput) => apiRequest<Parcel>(`/parcels/${id}/`, { method: "PATCH", body }),
  collect: (p: Parcel, collecting_agency?: number) => apiRequest<Parcel>(`/parcels/${p.id}/collect/`, { method: "POST", body: { version: p.version, expected_total: p.total, ...(collecting_agency ? { collecting_agency } : {}) } }),
  cancel: (p: Parcel, reason: string) => apiRequest<Parcel>(`/parcels/${p.id}/cancel/`, { method: "POST", body: { version: p.version, reason } }),
  issue: (p: Parcel) => apiRequest<{ parcel: Parcel; url: string }>(`/parcels/${p.id}/labels/`, { method: "POST", body: { version: p.version } }),
  removeUpload: (id: string) => apiRequest<void>(`/parcels/images/${id}/`, { method: "DELETE" }),
};
