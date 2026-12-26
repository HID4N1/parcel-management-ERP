# Karin Express ERP — authentication setup

Django 6.1, DRF and SimpleJWT serve `/api/v1/`. Next.js proxies same-origin `/api/` requests to Django. Development uses the existing SQLite database; production uses PostgreSQL. There is no public registration. Administrators manage agents at `/admin/agents` and chauffeurs at `/admin/drivers`; `/admin/users` redirects to Agents. `ADMIN`, `AGENT` and `DRIVER` are business roles; `is_staff` and `is_superuser` remain separate Django permissions. Agents belong to one agency, and an agency can have several agents. Deactivate accounts to preserve historical records.

## Local setup

Requires Python 3.13+, uv, Node.js and npm. Copy `backend/.env.example` to `backend/.env` and `frontend/.env.example` to `frontend/.env.local`. Set a fresh `DJANGO_SECRET_KEY` of at least 50 random characters in `backend/.env`. Keep both servers on `localhost`, or update allowed hosts, CSRF origins and proxy target for your hostnames. The development API target is `http://127.0.0.1:8000`; the browser calls `/api/v1/` on the Next.js origin. Local cookies intentionally allow HTTP.

```sh
cd backend
uv sync --locked
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

`createsuperuser` creates the real initial administrator with the `ADMIN` business role and Django staff and superuser privileges. Use `/admin/agents` or `/admin/drivers` in the ERP for subsequent agent and chauffeur accounts. Admin account management remains outside these two pages. New accounts have unusable passwords. The ERP displays a setup link to the administrator, who copies it and sends it to the account holder through a trusted channel. The public forgot-password form sends reset links through the configured SMTP service. Set `FRONTEND_BASE_URL` to an origin reachable by the recipient; a `localhost` link works only on the recipient's own machine. Each production environment must create its own initial administrator; never use smoke accounts there.

In another terminal:

```sh
cd frontend
npm ci
npm run dev
```

For development from a device on the local network, start Next.js with `npm run dev -- --hostname 0.0.0.0`. The development config allows `192.168.1.132` as an origin.

Optional development smoke accounts use dedicated `@example.test` addresses. Supply passwords through environment variables or corresponding `--admin-password`, `--agent-password`, `--driver-password` arguments. The command is idempotent for accounts it owns, refuses conflicting accounts and refuses production settings. It does not print passwords.

```sh
cd backend
SMOKE_ADMIN_PASSWORD='...' SMOKE_AGENT_PASSWORD='...' SMOKE_DRIVER_PASSWORD='...' uv run python manage.py seed_auth_smoke
```

The smoke addresses are `smoke-admin@example.test`, `smoke-agent@example.test`, and `smoke-driver@example.test`. The agent uses `Smoke Agency`.

## API and session behavior

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/v1/auth/csrf/` | Set CSRF cookie |
| POST | `/api/v1/auth/login/` | Email and password login |
| GET | `/api/v1/auth/me/` | Current user and agency name |
| POST | `/api/v1/auth/refresh/` | Rotate refresh and access cookies |
| POST | `/api/v1/auth/logout/` | Blacklist refresh and clear cookies |
| POST | `/api/v1/auth/password-reset/` | Request a reset email with account-neutral confirmation |
| POST | `/api/v1/auth/password-reset/check/` | Validate a link and identify initial setup |
| POST | `/api/v1/auth/password-reset/confirm/` | Set a password using the administrator-provided token |
| GET, POST | `/api/v1/users/` | Admin list/filter and create; creation returns `setup_link` |
| GET, PATCH | `/api/v1/users/{id}/` | Admin retrieve and update |
| POST | `/api/v1/users/{id}/activation/` | Admin activate/deactivate with `is_active` |
| POST | `/api/v1/users/{id}/password-reset/` | Admin generate a reset link |
| GET, POST | `/api/v1/agents/`, `/api/v1/drivers/` | Admin list/filter and create within a fixed role |
| GET, PATCH | `/api/v1/agents/{id}/`, `/api/v1/drivers/{id}/` | Admin retrieve and update within a fixed role |
| POST | `/api/v1/agents/{id}/activation/`, `/api/v1/drivers/{id}/activation/` | Admin activate/deactivate within a fixed role |
| POST | `/api/v1/agents/{id}/password-reset/`, `/api/v1/drivers/{id}/password-reset/` | Admin generate a link within a fixed role |

Partner status belongs to an agency (`Agency.is_partner`, default false); it grants no extra permissions. Agent responses expose the derived `agency_is_partner` context, and account endpoints reject partner-status writes. Agency creation, updates and the `is_partner` agency filter are Admin-controlled.

The scoped lists reject a role filter and cannot retrieve another role's ID. Agents support `search`, `agency`, `agency_is_partner`, `is_active` and `page`; chauffeurs support `search` (including phone), `is_active` and `page`. Scoped creation assigns the role on the server, and scoped updates reject role changes. The general `/users/` API remains available for separate Admin account management. Results are ordered by last name, first name and ID, with 20 records per page. The `setup_link` appears only in Admin-only creation and reset responses, which carry `Cache-Control: no-store, private`; list and detail responses omit it. Copy the link before closing the drawer. Ask an administrator for another link if it was lost. A generated link remains valid until the password changes or Django's reset-token timeout expires; generating another link does not revoke an earlier one. Reset actions and password confirmation are throttled.

JWTs are only in HttpOnly cookies scoped to `/api/`, with `SameSite=Lax`. Cookies are Secure in production. Unsafe requests require `X-CSRFToken` matching the readable Django `csrftoken` cookie, including login, refresh and logout. Access lasts five minutes; refresh lasts one day and rotates on use. Logout blacklists the refresh token, but a copied access token remains valid until its five-minute expiry. Changing an account password through Django admin invalidates its existing access and refresh tokens. The frontend retries an expired authenticated request once after a coordinated refresh.

Authentication endpoints are throttled. Authorization and active account status are checked against the database, including after a role change or deactivation. A password reset changes the password hash, invalidating existing access and refresh tokens. Logout still only blacklists its refresh token; a copied access token remains valid until its five-minute expiry. Existing Django admin sessions and any sessions outside the JWT cookie flow follow Django's own session behavior. The frontend route guard only handles navigation; backend permissions enforce API access.

## Production configuration

Use `DJANGO_SETTINGS_MODULE=config.settings.production`, HTTPS and PostgreSQL. Set `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and `FRONTEND_BASE_URL`. Set `FRONTEND_BASE_URL` to the public frontend origin so copied links work for recipients. Set `API_PROXY_TARGET` on the Next.js server to the internal Django URL. The proxy must replace client-supplied `X-Forwarded-Proto` and pass the real HTTPS state. Run `uv run python manage.py check --deploy`, `migrate`, and `collectstatic --noinput` with production settings before serving traffic. Configure the frontend and backend under the same public origin so cookies and CSRF work.

Configure a working SMTP service for public password recovery with `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` or `EMAIL_USE_SSL`, and `DEFAULT_FROM_EMAIL`. Without SMTP delivery, the account-neutral confirmation remains visible but no email arrives; an administrator can still generate a link from account management.

## Verification

```sh
cd backend
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run
uv run python manage.py test
cd ../frontend
npm run lint
npx tsc --noEmit
npm run build
```

## Django superuser administration

The backend's `/admin/` is Django admin, separate from the Next.js ColisDex `/admin/`
application pages. An active Django staff superuser can create, view, edit and
individually or bulk-delete all 11 project models: agencies, users, clients,
vehicles, pricing configuration, parcels, private parcel images, cash payments,
parcel events, label issuances and tracking counters. The business role does not
limit superuser administration. Staff without superuser status still need Django
model permissions; parcel writes and operational record writes remain reserved
for superusers, and existing staff parcel visibility rules still apply.

Parcel status, custody agency, prices, payment and print-lock dates, snapshots,
versions and tracking numbers can be corrected directly. Related records have
their own searchable admin pages, linked from each parcel; the parcel's inlines
provide inspection and change links. Image forms upload or replace private image
bytes in the database. Deleting an image row permanently removes those bytes in
the same transaction, with no external file to clean up. Temporary images without
a parcel can also be managed by superusers. User passwords use Django's standard
password creation and change pages; the user edit form never accepts a hash as a
new password.

These are deliberate maintenance operations. They do not run the application's
payment, quote, cancellation or label workflows and do not automatically reconcile
snapshots, payments, paid dates or labels with one another. Administrators must
keep any dependent business data consistent. Direct agency naming and assignment
to an inactive agency are superuser-only form/save exceptions; application model
validation and API behavior remain unchanged. Role/agency consistency, valid
field values, foreign keys and unique constraints remain enforced.

Protected deletion is explicit: open Delete (or select records and choose Delete
selected), inspect the confirmation page and follow the links to blocking records.
Delete each dependent record through its own confirmation page, or reassign it to
a valid parent, then retry the original deletion. Nothing protected is removed
automatically. Delete images, payments, labels and events before their parcels;
delete parcels before their clients, agencies or registering users. Clients also
protect their creator; agency assignments protect the agency. User deletion sets
pricing attribution to null and uses Django's existing relationships for admin
logs, tokens and permission memberships. Historical JSON snapshots are values,
not foreign keys, and are not rewritten by reassigning a record.

Database limitations remain: pricing permits exactly one possible row ID (`1`),
so delete/recreate is supported but a second tariff is prohibited. Quoting and
parcel registration require that configuration to exist; recreate it after
deletion before resuming those workflows. Reducing/deleting a tracking counter
can cause future generated tracking numbers to collide with existing parcels;
the uniqueness constraint still rejects duplicates. Parcel tracking
numbers and submission UUIDs, case-insensitive user emails, normalized vehicle
registrations, and tracking counter `(prefix, day)` pairs remain unique. Required
references cannot be orphaned; all existing PROTECT relationships remain. No
RESTRICT relationships exist in project models. Generated primary keys, submission
identifiers/fingerprints and automatic timestamps remain read-only. No migrations
or relationship changes are required. ColisDex frontend/API permissions, payment
and print locks, and application deletion restrictions are unaffected.

Admin regression coverage uses only disposable test data:

```sh
cd backend
.venv/bin/python manage.py check
.venv/bin/python manage.py test --noinput
.venv/bin/python manage.py makemigrations --check --dry-run
```
