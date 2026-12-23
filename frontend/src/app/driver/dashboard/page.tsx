import { Dashboard } from "@/components/layout/dashboard";
import { RoleGuard } from "@/components/layout/role-guard";

export default function Page() { return <RoleGuard role="driver"><Dashboard title="Tableau de bord chauffeur" /></RoleGuard>; }
