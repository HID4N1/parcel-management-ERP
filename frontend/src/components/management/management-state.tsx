import styles from "./management.module.css";

export function StatusBadge({ label, tone = "neutral" }: { label: string; tone?: "neutral" | "active" | "warning" | "danger" }) {
  return <span className={`${styles.badge} ${tone === "active" ? styles.badgeActive : tone === "warning" ? styles.badgeWarning : tone === "danger" ? styles.badgeDanger : ""}`}>{label}</span>;
}

export function TableSkeleton({ columns, label }: { columns: string[]; label: string }) {
  return <div className={styles.tableWrap} role="status" aria-label={label} aria-busy="true"><table><thead><tr>{columns.map(column => <th key={column} scope="col">{column}</th>)}</tr></thead><tbody>{[0, 1, 2, 3].map(row => <tr key={row} aria-hidden="true">{columns.map(column => <td key={column}><span className={styles.skeleton} /></td>)}</tr>)}</tbody></table></div>;
}
