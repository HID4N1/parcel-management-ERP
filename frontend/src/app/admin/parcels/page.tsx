import { ParcelsPage } from "@/components/parcels/parcels-page";
import { RoleGuard } from "@/components/layout/role-guard";
export default function Page() { return <RoleGuard role="admin"><ParcelsPage admin /></RoleGuard>; }
