import { RoleGuard } from "@/components/layout/role-guard";
import { PricingSettings } from "@/components/pricing/pricing-settings";

export default function Page() { return <RoleGuard role="admin"><PricingSettings /></RoleGuard>; }
