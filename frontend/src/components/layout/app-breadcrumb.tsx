"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { roleLabels, roleNavigation, type Role } from "@/lib/routes";

export function AppBreadcrumb() {
  const pathname = usePathname();
  const [role, section] = pathname.split("/").filter(Boolean);
  if (!role || !section || !(role in roleLabels)) return null;
  const dashboard = `/${role}/dashboard`;
  const currentLabel = roleNavigation[role as Role]
    .flatMap(group => group.items)
    .find(item => item.href === pathname)?.label ?? ({
      parcels: "Colis", trips: role === "driver" ? "Mes voyages" : "Voyages", users: "Utilisateurs",
    }[section] ?? section);

  return <nav className="app-breadcrumb app-breadcrumb-prominent" aria-label="Fil d’Ariane"><Link href={dashboard}>ColisDex</Link><span aria-hidden="true">&gt;</span><Link href={dashboard}>{role === "admin" ? "Admin" : roleLabels[role as Role]}</Link><span aria-hidden="true">&gt;</span><span aria-current="page">{currentLabel}</span></nav>;
}
