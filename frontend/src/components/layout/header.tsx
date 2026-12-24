"use client";

import { useEffect, useRef, useState, type RefObject } from "react";
import { useAuth } from "@/context/auth-context";
import { roleLabels, type Role } from "@/lib/routes";

export function Header({ role, menuRef, onMenu }: { role: Role; menuRef: RefObject<HTMLButtonElement | null>; onMenu: () => void }) {
  const { user, logout } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const menu = useRef<HTMLDivElement>(null), menuButton = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!menuOpen) return;
    function dismiss(event: KeyboardEvent) { if (event.key === "Escape") { setMenuOpen(false); menuButton.current?.focus(); } }
    function outside(event: PointerEvent) { if (!menu.current?.contains(event.target as Node)) setMenuOpen(false); }
    document.addEventListener("keydown", dismiss); document.addEventListener("pointerdown", outside);
    return () => { document.removeEventListener("keydown", dismiss); document.removeEventListener("pointerdown", outside); };
  }, [menuOpen]);
  return (
    <header className="app-header">
      <button ref={menuRef} className="mobile-menu-trigger" onClick={onMenu} aria-label="Ouvrir la navigation">☰</button>
      <span className="header-label">{user?.role === "AGENT" && user.agency_name ? `Agence : ${user.agency_name}${user.agency_is_partner ? " · Agence partenaire" : ""}` : "Espace de travail"}</span>
      <div className="user-menu" ref={menu}><button ref={menuButton} aria-expanded={menuOpen} aria-haspopup="true" onClick={() => setMenuOpen(value => !value)}>{user?.name || roleLabels[role]}</button>{menuOpen && <div className="user-menu-popover"><span>{user?.email}</span><button onClick={() => { setMenuOpen(false); void logout(); }}>Se déconnecter</button></div>}</div>
    </header>
  );
}
