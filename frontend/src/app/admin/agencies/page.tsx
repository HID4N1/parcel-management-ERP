import { RoleGuard } from "@/components/layout/role-guard";
import { AgenciesPage } from "./agencies-page";

export default function Page() {
  return <RoleGuard role="admin"><AgenciesPage /></RoleGuard>;
}
