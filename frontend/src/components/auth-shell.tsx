import Link from "next/link";
import type { ReactNode } from "react";
import styles from "./auth-shell.module.css";

export { styles as authStyles };

export function AuthShell({ title, description, children }: { title: string; description?: string; children?: ReactNode }) {
  return <main className={styles.shell}>
    <aside className={styles.brandPanel} aria-label="ColisDex">
      <div className={styles.brandInner}>
        <Link href="/login" className={styles.wordmark}>ColisDex</Link>
        <p>Gérez les colis, du dépôt à la remise, dans un même espace.</p>
      </div>
      <div className={styles.brandLines} aria-hidden="true"><span /><span /><span /></div>
    </aside>
    <section className={styles.formPanel} aria-labelledby="auth-title">
      <div className={styles.mobileBrand}>ColisDex</div>
      <div className={styles.content}>
        <h1 id="auth-title" tabIndex={-1}>{title}</h1>
        {description && <p className={styles.description}>{description}</p>}
        {children}
      </div>
    </section>
  </main>;
}
