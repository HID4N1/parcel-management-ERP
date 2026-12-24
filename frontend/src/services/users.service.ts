import { apiRequest } from "@/lib/api-client";

export type ManagedKind = "agents" | "drivers";
export type Account = { id: number; first_name: string; last_name: string; email: string; phone: string; role: "ADMIN" | "AGENT" | "DRIVER"; agency: number | null; agency_name: string | null; agency_country: string | null; agency_is_active: boolean | null; agency_is_partner: boolean | null; is_active: boolean };
export type AccountInput = Pick<Account, "first_name" | "last_name" | "email" | "phone" | "agency">;
export type AccountPage = { count: number; next: string | null; previous: string | null; results: Account[] };
export type AccountFilters = { search: string; agency: string; agency_is_partner: string; is_active: string; page: number };

function inputFor(kind: ManagedKind, input: AccountInput) {
  const common = { first_name: input.first_name, last_name: input.last_name, email: input.email, phone: input.phone };
  return kind === "agents" ? { ...common, agency: input.agency } : common;
}

export function accountService(kind: ManagedKind) {
  const base = `/${kind}/`;
  return {
    list(filters: AccountFilters) {
      const params = new URLSearchParams();
      Object.entries(filters).forEach(([key, value]) => {
        if (value !== "" && (kind === "agents" || (key !== "agency" && key !== "agency_is_partner"))) params.set(key, String(value));
      });
      return apiRequest<AccountPage>(`${base}?${params}`);
    },
    get(id: number) { return apiRequest<Account>(`${base}${id}/`); },
    create(input: AccountInput) { return apiRequest<Account & { setup_link: string }>(base, { method: "POST", body: inputFor(kind, input) }); },
    update(id: number, input: AccountInput) { return apiRequest<Account>(`${base}${id}/`, { method: "PATCH", body: inputFor(kind, input) }); },
    activate(id: number, is_active: boolean) { return apiRequest<Account>(`${base}${id}/activation/`, { method: "POST", body: { is_active } }); },
    generateResetLink(id: number) { return apiRequest<{ setup_link: string }>(`${base}${id}/password-reset/`, { method: "POST" }); },
  };
}
