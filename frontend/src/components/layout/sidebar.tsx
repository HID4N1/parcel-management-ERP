"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { roleNavigation, type Role } from "@/lib/routes";

export function Sidebar({ role }: { role: Role }) {
  const pathname = usePathname();

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">Gestion des colis</div>
      <nav aria-label="Navigation principale" className="sidebar-nav">
        {roleNavigation[role].map(({ href, label }) => {
          const active = pathname === href;
          return (
            <Link
              key={href}
              href={href}
              aria-current={active ? "page" : undefined}
              className={`nav-link${active ? " nav-link-active" : ""}`}
            >
              {label}
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
