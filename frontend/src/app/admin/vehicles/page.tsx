import { RoleGuard } from "@/components/layout/role-guard";
import { VehiclesPage } from "./vehicles-page";

export default function Page() {
  return <RoleGuard role="admin"><VehiclesPage /></RoleGuard>;
}
