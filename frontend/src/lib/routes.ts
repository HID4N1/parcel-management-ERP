export type Role = "admin" | "agent" | "driver";

export type NavigationItem = { href?: string; label: string };
export type NavigationGroup = { label?: string; items: NavigationItem[] };

export const routes = {
  login: "/login",
  admin: {
    dashboard: "/admin/dashboard",
    clients: "/admin/clients",
    agencies: "/admin/agencies",
    agents: "/admin/agents",
    drivers: "/admin/drivers",
    vehicles: "/admin/vehicles",
    parcels: "/admin/parcels",
    payments: "/admin/payments",
    trips: "/admin/trips",
    pricing: "/admin/pricing",
  },
  agent: {
    dashboard: "/agent/dashboard",
    clients: "/agent/clients",
    parcels: "/agent/parcels",
    payments: "/agent/payments",
    trips: "/agent/trips",
    pricing: "/agent/pricing",
  },
  driver: {
    dashboard: "/driver/dashboard",
    trips: "/driver/trips",
  },
} as const;

export const roleLabels: Record<Role, string> = {
  admin: "Administration",
  agent: "Agent",
  driver: "Chauffeur",
};

export const roleNavigation: Record<Role, NavigationGroup[]> = {
  admin: [
    { items: [{ href: routes.admin.dashboard, label: "Tableau de bord" }] },
    { label: "Opérations", items: [{ href: routes.admin.parcels, label: "Colis" }, { label: "Voyages" }] },
    { label: "Gestion", items: [{ href: routes.admin.clients, label: "Clients" }, { href: routes.admin.agencies, label: "Agences" }, { href: routes.admin.agents, label: "Agents" }, { href: routes.admin.drivers, label: "Chauffeurs" }, { href: routes.admin.vehicles, label: "Véhicules" }] },
    { label: "Finance", items: [{ href: routes.admin.payments, label: "Paiements" }] },
    { label: "Configuration", items: [{ href: routes.admin.pricing, label: "Tarification" }] },
  ],
  agent: [
    { items: [{ href: routes.agent.dashboard, label: "Tableau de bord" }, { href: routes.agent.parcels, label: "Colis" }, { href: routes.agent.payments, label: "Paiements" }, { href: routes.agent.clients, label: "Clients" }, { href: routes.agent.pricing, label: "Simulation tarifaire" }] },
  ],
  driver: [
    { items: [{ href: routes.driver.dashboard, label: "Tableau de bord" }, { label: "Mes voyages" }] },
  ],
};
