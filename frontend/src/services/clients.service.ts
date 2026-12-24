import { apiRequest } from "@/lib/api-client";

export type ClientSummary = { id: number; first_name: string; last_name: string; phone: string; city: string; country: string };
export type Client = ClientSummary & { identity_number: string; address: string; created_at: string; updated_at: string; created_by: number };
export type ClientInput = Pick<Client, "first_name" | "last_name" | "phone" | "identity_number" | "address" | "city" | "country">;
export type ClientCreateInput = Omit<ClientInput, "city" | "country"> & Partial<Pick<ClientInput, "city" | "country">>;
export type ClientPage = { count: number; next: string | null; previous: string | null; results: ClientSummary[] };

export const clientsService = {
  list(search: string, page: number) {
    const params = new URLSearchParams({ page: String(page) });
    if (search) params.set("search", search);
    return apiRequest<ClientPage>(`/clients/?${params}`);
  },
  get(id: number) { return apiRequest<Client>(`/clients/${id}/`); },
  create(input: ClientCreateInput) { return apiRequest<Client>("/clients/", { method: "POST", body: input }); },
  update(id: number, input: ClientInput) { return apiRequest<Client>(`/clients/${id}/`, { method: "PATCH", body: input }); },
  duplicates(input: ClientInput) { return apiRequest<{ results: ClientSummary[] }>("/clients/duplicates/", { method: "POST", body: input }); },
};
