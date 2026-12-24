import { MobileMenuButton } from "./app-shell";

export function OperationalPage({ title, description }: { title: string; description: string }) {
  return (
    <section className="page-section" aria-labelledby="page-title">
      <div className="page-heading">
        <MobileMenuButton />
        <div className="page-heading-content"><h1 id="page-title">{title}</h1><p>{description}</p></div>
      </div>
      <div className="empty-content" role="status">Aucune donnée disponible.</div>
    </section>
  );
}
