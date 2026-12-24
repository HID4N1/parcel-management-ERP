import { ClientsPage } from "@/components/clients/clients-page";
import { RoleGuard } from "@/components/layout/role-guard";

export default function Page() { return <RoleGuard role="admin"><ClientsPage canEdit /></RoleGuard>; }
