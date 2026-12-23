import { OperationalPage } from "@/components/layout/operational-page";
import { RoleGuard } from "@/components/layout/role-guard";

export default function Page() {
  return <RoleGuard role="driver"><OperationalPage title="Trajets" description="Consultez vos trajets." /></RoleGuard>;
}
