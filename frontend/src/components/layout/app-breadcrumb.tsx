"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

export function AppBreadcrumb({ prominent = false, currentLabel }: { prominent?: boolean; currentLabel?: string } = {}) {
  const [role, section] = usePathname().split("/").filter(Boolean);
  if (!role || !section) return null;
  const dashboard = `/${role}/dashboard`;

  return <nav className={`app-breadcrumb${prominent ? " app-breadcrumb-prominent" : ""}`} aria-label="Fil d’Ariane"><Link href={dashboard}>{prominent ? "ColisDex" : "colisdex"}</Link><span aria-hidden="true">&gt;</span><Link href={dashboard}>{prominent && role === "admin" ? "Admin" : role}</Link><span aria-hidden="true">&gt;</span><span aria-current="page">{currentLabel ?? section}</span></nav>;
}
