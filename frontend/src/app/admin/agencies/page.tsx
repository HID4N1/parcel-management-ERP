import { OperationalPage } from "@/components/layout/operational-page";
import { RoleGuard } from "@/components/layout/role-guard";

export default function Page() {
  return <RoleGuard role="admin"><OperationalPage title="Agences" description="Consultez les agences du réseau." /></RoleGuard>;
}
