"use client";
import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { authService, type User } from "@/services/auth.service";
import { ApiError, onSessionExpired } from "@/lib/api-client";
import { routes } from "@/lib/routes";

const dashboard = (role: User["role"]) => role === "ADMIN" ? routes.admin.dashboard : role === "AGENT" ? routes.agent.dashboard : routes.driver.dashboard;
export function safeDestination(value: string | null, role: User["role"]) {
  if (!value || !value.startsWith("/") || value.startsWith("//") || value.includes("\\") || value.includes("?")) return dashboard(role);
  const root = `/${role.toLowerCase()}/`;
  return value.startsWith(root) ? value : dashboard(role);
}

type AuthContextValue = { user: User | null; loading: boolean; accessError: string | null; logoutRevision: number; login: (email: string, password: string, next?: string | null) => Promise<void>; clearSession: () => void; logout: () => Promise<void> };
const AuthContext = createContext<AuthContextValue | null>(null);
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [accessError, setAccessError] = useState<string | null>(null);
  const [logoutRevision, setLogoutRevision] = useState(0);
  const sessionVersion = useRef(0);
  const router = useRouter();
  useEffect(() => {
    const version = sessionVersion.current;
    onSessionExpired(() => {
      setUser(null);
      const path = window.location.pathname;
      const next = /^\/(admin|agent|driver)\//.test(path) ? `&next=${encodeURIComponent(path)}` : "";
      router.replace(`${routes.login}?reason=session-expired${next}`);
    });
    authService.me().then(result => { if (version === sessionVersion.current) { setUser(result.user); setAccessError(null); } }).catch(error => { if (version === sessionVersion.current) { setUser(null); if (error instanceof ApiError && error.code === "agency_inactive") setAccessError(error.message); } }).finally(() => setLoading(false));
    return () => onSessionExpired(() => {});
  }, [router]);
  const login = useCallback(async (email: string, password: string, next?: string | null) => {
    const result = await authService.login(email, password);
    setAccessError(null);
    setUser(result.user);
    router.replace(safeDestination(next || null, result.user.role));
  }, [router]);
  const clearSession = useCallback(() => { sessionVersion.current += 1; setUser(null); setAccessError(null); setLoading(false); }, []);
  const logout = useCallback(async () => {
    try { await authService.logout(); } finally { setUser(null); setAccessError(null); setLogoutRevision(value => value + 1); router.replace(routes.login); }
  }, [router]);
  return <AuthContext.Provider value={{ user, loading, accessError, logoutRevision, login, clearSession, logout }}>{children}</AuthContext.Provider>;
}
export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("AuthProvider missing");
  return context;
}
