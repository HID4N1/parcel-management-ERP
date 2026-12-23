# Karin Express ERP — authentication setup

Django 6.1, DRF and SimpleJWT serve `/api/v1/`. Next.js proxies same-origin `/api/` requests to Django. Development uses the existing SQLite database; production uses PostgreSQL. No public registration or business APIs are exposed. Staff can create accounts in Django admin. `ADMIN`, `AGENT` and `DRIVER` are business roles; `is_staff` and `is_superuser` remain separate Django permissions. Agents belong to one agency, and an agency can have several agents. Deactivate accounts to preserve historical records.

## Local setup

Requires Python 3.13+, uv, Node.js and npm. Copy `backend/.env.example` to `backend/.env` and `frontend/.env.example` to `frontend/.env.local`. Set a fresh `DJANGO_SECRET_KEY` of at least 50 random characters in `backend/.env`. Keep both servers on `localhost`, or update allowed hosts, CSRF origins and proxy target for your hostnames. The development API target is `http://127.0.0.1:8000`; the browser calls `/api/v1/` on the Next.js origin. Local cookies intentionally allow HTTP.

```sh
cd backend
uv sync --locked
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

`createsuperuser` creates the real initial administrator with the `ADMIN` business role and Django staff and superuser privileges. Use Django admin at `http://localhost:8000/admin/` to create or manage subsequent accounts. Set agency and partner status only for agents. Each production environment must create its own initial administrator; never use smoke accounts there.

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

JWTs are only in HttpOnly cookies scoped to `/api/`, with `SameSite=Lax`. Cookies are Secure in production. Unsafe requests require `X-CSRFToken` matching the readable Django `csrftoken` cookie, including login, refresh and logout. Access lasts five minutes; refresh lasts one day and rotates on use. Logout blacklists the refresh token, but a copied access token remains valid until its five-minute expiry. Changing an account password through Django admin invalidates its existing access and refresh tokens. The frontend retries an expired authenticated request once after a coordinated refresh.

Authentication endpoints are throttled. Authorization and active account status are checked against the database, including after a role change. The frontend route guard only handles navigation; backend permissions `IsAdmin`, `IsAgent`, and `IsDriver` are ready for future APIs.

## Production configuration

Use `DJANGO_SETTINGS_MODULE=config.settings.production`, HTTPS and PostgreSQL. Set `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_HOST`. Set `API_PROXY_TARGET` on the Next.js server to the internal Django URL. The proxy must replace client-supplied `X-Forwarded-Proto` and pass the real HTTPS state. Run `uv run python manage.py check --deploy`, `migrate`, and `collectstatic --noinput` with production settings before serving traffic. Configure the frontend and backend under the same public origin so cookies and CSRF work.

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
