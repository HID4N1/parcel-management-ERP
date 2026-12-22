# Karin Express ERP — Phase 0 setup

The backend uses Django 6.1, Django REST Framework, SimpleJWT and uv. The frontend uses Next.js and TypeScript. Business APIs and login are not implemented yet; `/api/v1/health/` is public, and future DRF endpoints require authentication by default.

## Local development

Requirements: Python 3.13+, uv, Node.js and npm. Run these commands from the repository root:

```sh
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env.local
```

Replace `DJANGO_SECRET_KEY` in `backend/.env` with a newly generated random value of at least 50 characters. The previous generated key was tracked in Git and must never be reused. Set the frontend origin in `DJANGO_CORS_ALLOWED_ORIGINS` and `DJANGO_CSRF_TRUSTED_ORIGINS` if it differs from the example. These are explicit, comma-separated origin lists; do not use wildcards. The development database remains `backend/db.sqlite3`.

```sh
cd backend
uv sync --locked
uv run python manage.py check
uv run python manage.py migrate
uv run python manage.py runserver
```

In another terminal:

```sh
cd frontend
npm ci
npm run dev
```

The frontend's `NEXT_PUBLIC_API_BASE_URL` includes `/api/v1` and is embedded in browser code at build time. It is an address, never a place for credentials. The existing login form and role pages are presentation only.

## Production configuration

Set `DJANGO_SETTINGS_MODULE=config.settings.production` for management commands and server processes. WSGI and ASGI default to production settings; `manage.py` defaults to development unless overridden. Set these environment variables through the deployment platform:

| Variable | Purpose |
| --- | --- |
| `DJANGO_SECRET_KEY` | New random value, at least 50 characters; required in every environment |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated API hostnames; required in production |
| `DJANGO_CORS_ALLOWED_ORIGINS` | Explicit browser origins; empty denies cross-origin access |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Explicit trusted origins; required in production |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` | PostgreSQL connection; required in production |
| `POSTGRES_PORT` | PostgreSQL port, default `5432` |
| `DJANGO_EMAIL_HOST` | SMTP host; required in production |
| `DJANGO_EMAIL_PORT`, `DJANGO_EMAIL_USER`, `DJANGO_EMAIL_PASSWORD` | SMTP details, if needed; port defaults to `587` with TLS |
| `NEXT_PUBLIC_API_BASE_URL` | Public frontend API root, including `/api/v1` |

The production settings assume a trusted HTTPS reverse proxy that **replaces** client-supplied `X-Forwarded-Proto` and passes `https` for secure requests. Do not expose Django directly behind a proxy that forwards the client's header unchanged. Django redirects HTTP to HTTPS, marks session and CSRF cookies secure, and starts with one hour of HSTS. Increase HSTS only after validating HTTPS across the deployment. The proxy must serve collected static files or route them to a static file service.

Before starting production, run `uv run python manage.py check --deploy`, `uv run python manage.py migrate`, and `uv run python manage.py collectstatic --noinput` with production settings. Configure the frontend URL for the deployed API before `npm run build`; changes to `NEXT_PUBLIC_` values require a rebuild.

The SimpleJWT authentication class is configured, but no login or token endpoint exists in Phase 0. Session transport and CSRF handling for connected authentication must be decided before implementing those endpoints.
