# Paiements

`/admin/payments` and `/agent/payments` report the existing `CashPayment` rows.
Collection still uses `POST /api/v1/parcels/{id}/collect/` and `collect_cash`;
there is no second payment model, migration or application write API for payments.

## Read API

- `GET /api/v1/payments/`: 20 records per page, ordered by `-collected_at, -id`.
- `GET /api/v1/payments/{id}/`: read-only detail; unknown or out-of-scope IDs return 404.

List parameters: `page`, `search` (tracking substring), `date_from`, `date_to`
(ISO dates, inclusive calendar days in Africa/Casablanca), `collector` (user ID),
`collecting_agency` (agency ID, ADMIN only). Invalid dates, reversed ranges and
invalid filter IDs return 400. Agents cannot submit the collecting-agency filter.

The list returns DRF `count`, `next`, `previous`, `results`, plus:

- `summary.payment_count`: all matching records across every page.
- `summary.total_collected_mad`: decimal string sum of matching MAD collections.
- `options.collectors`: collector ID/name options from the user's entire authorized
  collection set, including inactive collectors with historical collections.
- `options.agencies`: collecting-agency options for ADMIN, including inactive agencies.

Each result/detail includes the existing payment `id` as its reference, parcel ID,
tracking number, amount/currency, collected timestamp, collecting agency ID and
historical snapshot, collector ID and recorded name, current parcel status/label,
and `can_open_parcel`. The latter checks current parcel visibility independently;
it controls the link to the existing authorized parcel detail panel.

## Authorization and historical data

Business ADMIN sees all collections. An active AGENT of an active agency sees
only collections whose `collecting_agency_id` equals their agency, regardless of
who collected or which agencies can see the parcel. DRIVER is denied even when
also a Django superuser. Direct detail requests, summaries and filter options use
the same scope. Parcel details preserve the paid state but suppress another
agency's embedded payment details. Django admin CRUD and collection rules remain
unchanged.

Cancelled parcels keep their payments and totals and display an explicit notice.
Foreign keys to parcel, agency and collector remain non-null and PROTECT: a payment
cannot survive removal of its referenced records. If payment is explicitly deleted
in admin, list results omit it and direct detail returns 404. Blank historical names
or missing snapshot names render a dash; no replacement identities are invented.

Normal application collections are MAD. If admin maintenance records another
currency, its actual amount/currency remains visible and its record is counted;
only MAD amounts contribute to the explicitly labelled MAD summary. No currency
conversion or financial reconciliation is performed.

## Verification

`app.shipments.test_payments` covers ADMIN access, agency isolation, direct IDs,
inactive users/agencies, DRIVER denial, combined filters, seasonal Casablanca date
boundaries, totals across pages, stable timestamp ties, cancelled collections,
read-only methods, protected references, removed payments, independent parcel
visibility and existing duplicate/full-payment/price-lock behavior.

Run repository Django checks/tests and migration checks, frontend lint, TypeScript,
tests and build. Browser review should use disposable records, never existing
operational data.

Verified on 2026-12-26: Django check and migration-drift check passed; all 116
Django tests passed, including the 8 payment reporting tests. Frontend lint,
explicit TypeScript check, all 12 existing frontend tests and production build
passed. Chrome verified both roles at 320, 390, 768, 1024 and 1440px, pagination,
tracking keyboard activation, Escape/focus restoration, cancellation notices,
mobile navigation, no-results/reset and a simulated API failure with retry while
retaining existing rows. No page overflow or uncaught browser errors was observed.
Browser requests were routed to an isolated Django test server and disposable
database; the user's existing development server was left running. Mobile review
used browser viewport emulation, not physical devices.
