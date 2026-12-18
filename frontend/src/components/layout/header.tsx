import { roleLabels, type Role } from "@/lib/routes";

export function Header({ role }: { role: Role }) {
  return (
    <header className="app-header">
      <span className="header-label">Espace de travail</span>
      <span className="role-badge">{roleLabels[role]}</span>
    </header>
  );
}
