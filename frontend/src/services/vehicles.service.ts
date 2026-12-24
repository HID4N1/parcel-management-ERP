import { apiRequest } from "@/lib/api-client";

export type Vehicle = {
  id: number; registration_number: string; is_active: boolean; created_at: string; updated_at: string;
};
export type VehiclePage = { count: number; next: string | null; previous: string | null; results: Vehicle[] };
export type VehicleFilters = { search: string; is_active: string; page: number };

export const vehiclesService = {
  list(filters: VehicleFilters) {
    const params = new URLSearchParams({ page: String(filters.page) });
    if (filters.search) params.set("search", filters.search);
    if (filters.is_active) params.set("is_active", filters.is_active);
    return apiRequest<VehiclePage>(`/vehicles/?${params}`);
  },
  get(id: number) { return apiRequest<Vehicle>(`/vehicles/${id}/`); },
  create(registration_number: string) { return apiRequest<Vehicle>("/vehicles/", { method: "POST", body: { registration_number } }); },
  update(id: number, registration_number: string) { return apiRequest<Vehicle>(`/vehicles/${id}/`, { method: "PATCH", body: { registration_number } }); },
  setActive(id: number, is_active: boolean) { return apiRequest<Vehicle>(`/vehicles/${id}/activation/`, { method: "POST", body: { is_active } }); },
};
