"use client";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { authService, type User } from "@/services/auth.service";
import { onSessionExpired } from "@/lib/api-client";
import { routes } from "@/lib/routes";

const dashboard = (role: User["role"]) => role === "ADMIN" ? routes.admin.dashboard : role === "AGENT" ? routes.agent.dashboard : routes.driver.dashboard;
export function safeDestination(value: string | null, role: User["role"]) {
  if (!value || !value.startsWith("/") || value.startsWith("//") || value.includes("\\") || value.includes("?")) return dashboard(role);
  const root = `/${role.toLowerCase()}/`;
  return value.startsWith(root) ? value : dashboard(role);
}

type AuthContextValue = { user: User | null; loading: boolean; login: (email: string, password: string, next?: string | null) => Promise<void>; logout: () => Promise<void> };
const AuthContext = createContext<AuthContextValue | null>(null);
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();
  useEffect(() => {
    onSessionExpired(() => { setUser(null); router.replace(routes.login); });
    authService.me().then(result => setUser(result.user)).catch(() => setUser(null)).finally(() => setLoading(false));
    return () => onSessionExpired(() => {});
  }, [router]);
  const login = useCallback(async (email: string, password: string, next?: string | null) => {
    const result = await authService.login(email, password);
    setUser(result.user);
    router.replace(safeDestination(next || null, result.user.role));
  }, [router]);
  const logout = useCallback(async () => {
    try { await authService.logout(); } finally { setUser(null); router.replace(routes.login); }
  }, [router]);
  return <AuthContext.Provider value={{ user, loading, login, logout }}>{children}</AuthContext.Provider>;
}
export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("AuthProvider missing");
  return context;
}
