"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { roleNavigation, type Role } from "@/lib/routes";

export function Sidebar({ role, mobile = false, onNavigate }: { role: Role; mobile?: boolean; onNavigate?: () => void }) {
  const pathname = usePathname();

  return (
    <aside className={`sidebar${mobile ? " sidebar-mobile" : ""}`}>
      <div className="sidebar-brand">Karim Express</div>
      <nav aria-label="Navigation principale" className="sidebar-nav">
        {roleNavigation[role].map((group, index) => <div className="nav-group" key={group.label || index}>{group.label && group.items.some(item => item.href) && <span className="nav-group-label">{group.label}</span>}{group.items.filter(item => item.href).map(({ href, label }) => {
          const active = pathname === href;
          return (
            <Link
              key={href!}
              href={href!}
              aria-current={active ? "page" : undefined}
              className={`nav-link${active ? " nav-link-active" : ""}`}
              onClick={onNavigate}
            >
              {label}
            </Link>
          );
        })}</div>)}
      </nav>
    </aside>
  );
}
