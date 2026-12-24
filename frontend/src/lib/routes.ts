export type Role = "admin" | "agent" | "driver";

export type NavigationItem = { href: string; label: string };

export const routes = {
  login: "/login",
  admin: {
    dashboard: "/admin/dashboard",
    agencies: "/admin/agencies",
    agents: "/admin/agents",
    drivers: "/admin/drivers",
    parcels: "/admin/parcels",
    trips: "/admin/trips",
  },
  agent: {
    dashboard: "/agent/dashboard",
    parcels: "/agent/parcels",
    trips: "/agent/trips",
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

export const roleNavigation: Record<Role, NavigationItem[]> = {
  admin: [
    { href: routes.admin.dashboard, label: "Tableau de bord" },
    { href: routes.admin.agencies, label: "Agences" },
    { href: routes.admin.agents, label: "Agents" },
    { href: routes.admin.drivers, label: "Chauffeurs" },
    { href: routes.admin.parcels, label: "Colis" },
    { href: routes.admin.trips, label: "Trajets" },
  ],
  agent: [
    { href: routes.agent.dashboard, label: "Tableau de bord" },
    { href: routes.agent.parcels, label: "Colis" },
    { href: routes.agent.trips, label: "Trajets" },
  ],
  driver: [
    { href: routes.driver.dashboard, label: "Tableau de bord" },
    { href: routes.driver.trips, label: "Trajets" },
  ],
};
