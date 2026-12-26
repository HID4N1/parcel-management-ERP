import { apiRequest } from "@/lib/api-client";
import type { AgencySnapshot } from "./parcels.service";
import type { FilterOption } from "@/components/management/filters";

export type Payment = {
  id: number; parcel: number; tracking_number: string; amount: string; currency: string;
  collected_at: string; collecting_agency: number; agency_snapshot: Partial<AgencySnapshot>;
  collector: number; collector_name: string; parcel_status: string; parcel_status_label: string;
  can_open_parcel: boolean;
};
export type PaymentPage = {
  count: number; next: string | null; previous: string | null; results: Payment[];
  summary: { total_collected_mad: string; payment_count: number };
  options: { collectors: FilterOption[]; agencies?: FilterOption[] };
};
export const paymentsService = {
  list: (params: URLSearchParams, signal?: AbortSignal) => apiRequest<PaymentPage>(`/payments/?${params}`, { signal }),
  get: (id: number, signal?: AbortSignal) => apiRequest<Payment>(`/payments/${id}/`, { signal }),
};
