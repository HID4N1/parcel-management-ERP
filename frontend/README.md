This is a [Next.js](https://nextjs.org) project bootstrapped with [`create-next-app`](https://nextjs.org/docs/app/api-reference/cli/create-next-app).

## Getting Started

First, run the development server:

```bash
npm run dev
# or
yarn dev
# or
pnpm dev
# or
bun dev
```

Open [http://localhost:3000](http://localhost:3000) with your browser to see the result.

You can start editing the page by modifying `app/page.tsx`. The page auto-updates as you edit the file.

This project uses [`next/font`](https://nextjs.org/docs/app/building-your-application/optimizing/fonts) to automatically optimize and load [Geist](https://vercel.com/font), a new font family for Vercel.

## Learn More

To learn more about Next.js, take a look at the following resources:

- [Next.js Documentation](https://nextjs.org/docs) - learn about Next.js features and API.
- [Learn Next.js](https://nextjs.org/learn) - an interactive Next.js tutorial.

You can check out [the Next.js GitHub repository](https://github.com/vercel/next.js) - your feedback and contributions are welcome!

## Deploy on Vercel

The easiest way to deploy your Next.js app is to use the [Vercel Platform](https://vercel.com/new?utm_medium=default-template&filter=next.js&utm_source=create-next-app&utm_campaign=create-next-app-readme) from the creators of Next.js.

Check out our [Next.js deployment documentation](https://nextjs.org/docs/app/building-your-application/deploying) for more details.
# Management UI baseline

The Admin, Agent and Driver workspaces use `AppShell` with one role-based navigation configuration in `src/lib/routes.ts`. Navigation groups include planned modules, but `Sidebar` renders only entries with an implemented destination. The current sidebar shows Admin: Dashboard, Clients, Agencies, Agents and Drivers; Agent: Dashboard and Clients; Driver: Dashboard. Parcels, Voyages, Vehicles, Payments and Pricing remain in the configuration without links until their pages provide real workflows. Backend permissions remain authoritative.

The shell uses a navy desktop sidebar, compact top bar with user and agency context, and a mobile navigation drawer with Escape, focus trapping and focus restoration. Management pages use compact headers, search toolbars, paginated tables, name buttons for keyboard access, and right-side panels. Accounts and clients share panel and table styles; agencies use the same dimensions and action hierarchy. `CountrySelect` is shared by agencies and clients and keeps ISO country codes in API payloads.

Client API endpoints are `GET/POST /api/v1/clients/`, `GET/PATCH/PUT /api/v1/clients/{id}/`, and `POST /api/v1/clients/duplicates/`. The duplicate endpoint returns suggestions and does not merge or block creation. Apply the backend migrations with `python3 manage.py migrate` before using client management.
