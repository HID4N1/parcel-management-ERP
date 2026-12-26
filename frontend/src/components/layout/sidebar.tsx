"use client";

import type { ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/context/auth-context";
import { roleLabels, roleNavigation, type Role } from "@/lib/routes";

// Keyed by the last segment of the route, shared by every role.
const navIcons: Record<string, ReactNode> = {
  payments: <><rect x="2" y="5" width="20" height="14" rx="2" /><circle cx="12" cy="12" r="3" /><path d="M6 12h1M17 12h1" /></>,
  dashboard: <><rect x="3" y="3" width="7" height="9" rx="1" /><rect x="14" y="3" width="7" height="5" rx="1" /><rect x="14" y="12" width="7" height="9" rx="1" /><rect x="3" y="16" width="7" height="5" rx="1" /></>,
  parcels: <><path d="M21 8v8l-9 5-9-5V8l9-5 9 5Z" /><path d="m3 8 9 5 9-5M12 13v8M7.5 5.5l9 5" /></>,
  trips: <><circle cx="6" cy="19" r="2" /><circle cx="18" cy="5" r="2" /><path d="M8 19h8a3.5 3.5 0 0 0 0-7H8a3.5 3.5 0 0 1 0-7h8" /></>,
  clients: <><circle cx="9" cy="8" r="3.5" /><path d="M2.5 20a6.5 6.5 0 0 1 13 0M16 4.8a3.5 3.5 0 0 1 0 6.4M18.5 14.5a6.5 6.5 0 0 1 3 5.5" /></>,
  agencies: <><path d="M4 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16M16 10h2a2 2 0 0 1 2 2v9M2 21h20" /><path d="M8 7h4M8 11h4M8 15h4" /></>,
  agents: <><rect x="3" y="4" width="18" height="16" rx="2" /><circle cx="9" cy="10" r="2" /><path d="M5.5 16a3.5 3.5 0 0 1 7 0M15 9h3M15 13h3" /></>,
  drivers: <><circle cx="12" cy="12" r="9" /><circle cx="12" cy="12" r="2.5" /><path d="M3.5 10.5 9.6 11M20.5 10.5l-6.1.5M12 14.5V21" /></>,
  vehicles: <><path d="M5 17H3a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h11v12H9M14 9h4l4 4v3a1 1 0 0 1-1 1h-1M14 17h2" /><circle cx="7" cy="17" r="2" /><circle cx="18" cy="17" r="2" /></>,
  pricing: <><path d="M3 4v7.2a2 2 0 0 0 .6 1.4l7.8 7.8a2 2 0 0 0 2.8 0l6.2-6.2a2 2 0 0 0 0-2.8l-7.8-7.8a2 2 0 0 0-1.4-.6H4a1 1 0 0 0-1 1Z" /><circle cx="7.5" cy="7.5" r="1" /></>,
};

function Icon({ children }: { children: ReactNode }) {
  return <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{children}</svg>;
}

function initials(name: string) {
  const words = name.trim().split(/\s+/);
  return [words[0], words.length > 1 ? words[words.length - 1] : ""].map(word => [...word][0] ?? "").join("").toLocaleUpperCase("fr");
}

export function Sidebar({ role, mobile = false, onNavigate }: { role: Role; mobile?: boolean; onNavigate?: () => void }) {
  const pathname = usePathname();
  const { user, logout } = useAuth();
  const displayName = user?.name || roleLabels[role];
  const groups = roleNavigation[role]
    .map(group => ({ label: group.label, items: group.items.flatMap(({ href, label }) => href ? [{ href, label }] : []) }))
    .filter(group => group.items.length > 0);

  return (
    <aside className={`sidebar${mobile ? " sidebar-mobile" : ""}`}>
      <div className="sidebar-brand">ColisDex</div>
      {user?.role === "AGENT" && user.agency_name && (
        <div className="sidebar-agency">
          <Icon>{navIcons.agencies}</Icon>
          <div>
            <div className="sidebar-agency-name">{user.agency_name}</div>
            {user.agency_is_partner && <div className="sidebar-agency-partner">Agence partenaire</div>}
          </div>
        </div>
      )}
      <nav aria-label="Navigation principale" className="sidebar-nav">
        {groups.map((group, index) => (
          <div className="nav-group" key={group.label || index}>
            {group.label && <span className="nav-group-label">{group.label}</span>}
            {group.items.map(({ href, label }) => {
              const active = pathname === href || pathname.startsWith(`${href}/`);
              return (
                <Link
                  key={href}
                  href={href}
                  aria-current={active ? "page" : undefined}
                  className={`nav-link${active ? " nav-link-active" : ""}`}
                  onClick={onNavigate}
                >
                  <span className="nav-link-icon"><Icon>{navIcons[href.split("/").at(-1)!]}</Icon></span>
                  {label}
                </Link>
              );
            })}
          </div>
        ))}
      </nav>
      <div className="sidebar-account">
        <div className="sidebar-user">
          <span className="sidebar-avatar" aria-hidden="true">{initials(displayName)}</span>
          <div className="sidebar-user-text">
            <div className="sidebar-user-name">{displayName}</div>
            {displayName !== roleLabels[role] && <div className="sidebar-user-role">{roleLabels[role]}</div>}
          </div>
        </div>
        <button type="button" className="sidebar-logout" onClick={() => void logout()}>
          <Icon><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9" /></Icon>
          Se déconnecter
        </button>
      </div>
    </aside>
  );
}
