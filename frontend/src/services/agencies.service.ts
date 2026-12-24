import { apiRequest } from "@/lib/api-client";

export type Agency = {
  id: number; name: string; country: string; city: string; address: string;
  phone: string; is_hub: boolean; is_partner: boolean; lat: string | null; long: string | null;
  is_active: boolean; created_at: string; updated_at: string;
};
export type AgencyInput = Pick<Agency, "country" | "city" | "address" | "phone" | "is_hub" | "is_partner" | "lat" | "long">;
export type AgencyPage = { count: number; next: string | null; previous: string | null; results: Agency[] };
export type AgencyFilters = { search: string; is_partner: string; page: number };

export const agenciesService = {
  list(filters: AgencyFilters) {
    const params = new URLSearchParams({ page: String(filters.page) });
    if (filters.search) params.set("search", filters.search);
    if (filters.is_partner) params.set("is_partner", filters.is_partner);
    return apiRequest<AgencyPage>(`/agencies/?${params}`);
  },
  create(input: AgencyInput) { return apiRequest<Agency>("/agencies/", { method: "POST", body: input }); },
  get(id: number) { return apiRequest<Agency>(`/agencies/${id}/`); },
  update(id: number, input: AgencyInput) { return apiRequest<Agency>(`/agencies/${id}/`, { method: "PATCH", body: input }); },
  setActive(id: number, is_active: boolean) { return apiRequest<Agency>(`/agencies/${id}/activation/`, { method: "POST", body: { is_active } }); },
};
