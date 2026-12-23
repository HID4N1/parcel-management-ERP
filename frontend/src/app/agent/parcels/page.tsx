import { OperationalPage } from "@/components/layout/operational-page";
import { RoleGuard } from "@/components/layout/role-guard";

export default function Page() {
  return <RoleGuard role="agent"><OperationalPage title="Colis" description="Consultez les colis de votre agence." /></RoleGuard>;
}
