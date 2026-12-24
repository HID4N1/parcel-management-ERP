import { RoleGuard } from "@/components/layout/role-guard";
import { MobileMenuButton } from "@/components/layout/app-shell";
import { PricingPreview } from "@/components/pricing/pricing-preview";
import styles from "@/components/pricing/pricing.module.css";

export default function Page() { return <RoleGuard role="agent"><div className={styles.page}><header className={styles.heading}><MobileMenuButton /><div><h1>Simulation tarifaire</h1><p>Estimez le montant d’un colis avec les paramètres en vigueur.</p></div></header><div className={styles.agentContent}><PricingPreview /></div></div></RoleGuard>; }
