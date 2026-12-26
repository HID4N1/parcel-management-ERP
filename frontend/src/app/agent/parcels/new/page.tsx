import { ParcelRegistration } from "@/components/parcels/registration";
import { RoleGuard } from "@/components/layout/role-guard";
export default function Page() { return <RoleGuard role="agent"><ParcelRegistration /></RoleGuard>; }
