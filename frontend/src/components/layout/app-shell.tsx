"use client";

import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import type { Role } from "@/lib/routes";
import { Sidebar } from "./sidebar";
import { AppBreadcrumb } from "./app-breadcrumb";

const MobileNavigation = createContext<{ open: (button: HTMLButtonElement) => void } | null>(null);

export function MobileMenuButton() {
  const navigation = useContext(MobileNavigation);
  if (!navigation) return null;
  return <button type="button" className="mobile-menu-trigger" onClick={event => navigation.open(event.currentTarget)} aria-label="Ouvrir la navigation" aria-haspopup="dialog">☰</button>;
}

export function AppShell({ role, children }: { role: Role; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const trigger = useRef<HTMLButtonElement>(null), drawer = useRef<HTMLDivElement>(null), close = useRef<HTMLButtonElement>(null), openedOnce = useRef(false);
  useEffect(() => { if (open) { openedOnce.current = true; close.current?.focus(); } else if (openedOnce.current) trigger.current?.focus(); }, [open]);
  useEffect(() => {
    if (!open) return;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.body.style.overflow = previous; };
  }, [open]);
  useEffect(() => {
    if (!open) return;
    function key(event: KeyboardEvent) {
      if (event.key === "Escape") { event.preventDefault(); setOpen(false); }
      if (event.key === "Tab") {
        const controls = [...(drawer.current?.querySelectorAll<HTMLElement>("button:not([disabled]), a[href]") || [])].filter(control => control.getClientRects().length);
        const first = controls[0], last = controls.at(-1);
        if (event.shiftKey && (document.activeElement === first || !drawer.current?.contains(document.activeElement))) { event.preventDefault(); last?.focus(); }
        else if (!event.shiftKey && (document.activeElement === last || !drawer.current?.contains(document.activeElement))) { event.preventDefault(); first?.focus(); }
      }
    }
    document.addEventListener("keydown", key);
    return () => document.removeEventListener("keydown", key);
  }, [open]);
  return (
    <MobileNavigation.Provider value={{ open: button => { trigger.current = button; setOpen(true); } }}><div className="app-shell">
      <a className="skip-link" href="#main-content">Aller au contenu</a>
      <div className="desktop-sidebar"><Sidebar role={role} /></div>
      <div className="app-shell-body">
        <main id="main-content" className="main-content" inert={open}><AppBreadcrumb />{children}</main>
      </div>
      {open && <div className="mobile-nav-backdrop" onMouseDown={event => { if (event.target === event.currentTarget) setOpen(false); }}><div ref={drawer} role="dialog" aria-modal="true" aria-label="Navigation" className="mobile-nav-drawer"><button ref={close} className="mobile-nav-close" onClick={() => setOpen(false)} aria-label="Fermer la navigation">×</button><Sidebar role={role} mobile onNavigate={() => setOpen(false)} /></div></div>}
    </div></MobileNavigation.Provider>
  );
}
