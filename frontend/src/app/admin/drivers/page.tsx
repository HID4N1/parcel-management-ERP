import { RoleGuard } from "@/components/layout/role-guard";
import { AccountManagementPage } from "@/components/admin/account-management-page";

export default function Page() {
  return <RoleGuard role="admin"><AccountManagementPage kind="drivers" /></RoleGuard>;
}
