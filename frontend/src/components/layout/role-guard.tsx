"use client";
import { useEffect, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import { useAuth, safeDestination } from "@/context/auth-context";
import type { Role } from "@/lib/routes";

export function RoleGuard({ role, children }: { role: Role; children: ReactNode }) {
  const { user, loading, accessError, logout } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  useEffect(() => {
    if (!loading && !user && !accessError) router.replace(`/login?next=${encodeURIComponent(pathname)}`);
    else if (!loading && user && user.role.toLowerCase() !== role) router.replace(safeDestination(null, user.role));
  }, [loading, user, accessError, role, pathname, router]);
  if (accessError) return <main className="loading-state" role="alert"><div><p>{accessError}</p><button onClick={() => void logout()}>Se déconnecter</button></div></main>;
  if (loading || !user || user.role.toLowerCase() !== role) return <main className="loading-state" role="status">Chargement de votre espace…</main>;
  return <>{children}</>;
}
