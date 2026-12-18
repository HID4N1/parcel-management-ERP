import type { ReactNode } from "react";
import type { Role } from "@/lib/routes";
import { Header } from "./header";
import { Sidebar } from "./sidebar";

export function AppShell({ role, children }: { role: Role; children: ReactNode }) {
  return (
    <div className="app-shell">
      <Sidebar role={role} />
      <div className="app-shell-body">
        <Header role={role} />
        <main id="main-content" className="main-content">{children}</main>
      </div>
    </div>
  );
}
