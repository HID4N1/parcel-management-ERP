"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/context/auth-context";
import { roleLabels, roleNavigation, type Role } from "@/lib/routes";

export function Sidebar({ role, mobile = false, onNavigate }: { role: Role; mobile?: boolean; onNavigate?: () => void }) {
  const pathname = usePathname();
  const { user, logout } = useAuth();

  return (
    <aside className={`sidebar${mobile ? " sidebar-mobile" : ""}`}>
      <div className="sidebar-brand">ColisDex</div>
      {user?.role === "AGENT" && user.agency_name && <div className="sidebar-agency"><span>Agence : {user.agency_name}</span>{user.agency_is_partner && <span>Agence partenaire</span>}</div>}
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
      <div className="sidebar-account">
        <div className="sidebar-user-name">{user?.name || roleLabels[role]}</div>
        <div className="sidebar-user-role">{roleLabels[role]}</div>
        <button type="button" className="sidebar-logout" onClick={() => void logout()}>Se déconnecter</button>
      </div>
    </aside>
  );
}
