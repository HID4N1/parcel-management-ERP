import { apiRequest } from "@/lib/api-client";

export type User = { id: number; email: string; name: string; role: "ADMIN" | "AGENT" | "DRIVER"; agency_name: string | null; agency_city: string | null; agency_country: string | null; agency_is_partner: boolean | null };
export const authService = {
  me: () => apiRequest<{ user: User }>("/auth/me/"),
  login: (email: string, password: string) => apiRequest<{ user: User }>("/auth/login/", { method: "POST", body: { email, password } }),
  logout: () => apiRequest("/auth/logout/", { method: "POST" }),
};
