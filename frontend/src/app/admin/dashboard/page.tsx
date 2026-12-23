import { Dashboard } from "@/components/layout/dashboard";
import { RoleGuard } from "@/components/layout/role-guard";

export default function Page() { return <RoleGuard role="admin"><Dashboard title="Tableau de bord administrateur" /></RoleGuard>; }
