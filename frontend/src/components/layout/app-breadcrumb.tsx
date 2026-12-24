"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

export function AppBreadcrumb() {
  const [role, section] = usePathname().split("/").filter(Boolean);
  if (!role || !section) return null;
  const dashboard = `/${role}/dashboard`;

  return <nav className="app-breadcrumb" aria-label="Fil d’Ariane"><Link href={dashboard}>colisdex</Link><span aria-hidden="true">&gt;</span><Link href={dashboard}>{role}</Link><span aria-hidden="true">&gt;</span><span aria-current="page">{section}</span></nav>;
}
