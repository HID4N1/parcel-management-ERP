# Repository guidance

## Django admin and application workflows

Django superusers have direct CRUD access to every project-owned model through
Django admin. This includes operational parcels, private images, cash payments,
label issuances, events, tracking counters and pricing. Do not reintroduce
superuser read-only or deletion restrictions to enforce application business rules.
Use Django's user creation/change/password forms; never edit password hashes as
password inputs.

ColisDex business roles (`ADMIN`, `AGENT`, `DRIVER`) are separate from Django
`is_staff`, `is_superuser` and model permissions. Preserve existing frontend/API
permissions, agency visibility, payment, print-lock, history and deletion rules.
Ordinary staff must not inherit the superuser exceptions. Operational admin
writes remain superuser-only; existing staff views keep their visibility checks
and Django permissions. Other staff administration requires model permissions.

Keep business overrides explicit and confined to admin forms/save hooks. Do not
weaken shared models, services or API validation to enable admin maintenance.
Retain field validation, foreign keys, uniqueness and database constraints.
Generated IDs, submission identifiers and automatic timestamps stay read-only.

Keep PROTECT/RESTRICT relationships. Show dependencies on Django confirmation
pages and delete/reassign them explicitly through their own admin pages, working
from leaf records back to parents. Never silently cascade protected records.
Private parcel image bytes live in the database; deleting the row deletes its
content transactionally. Do not copy them to public media storage.

The pricing database constraint permits only ID 1. Admin may edit/delete/recreate
that row, but may not create another concurrent tariff. No schema change is
needed for admin CRUD. Tracking corrections use an admin-only form; application
tracking immutability remains enforced. Agency names can be entered directly by
superusers; application city-based naming remains unchanged. Superusers may
assign agents to inactive agencies; role/agency consistency remains validated.

## Verification

Use disposable Django test databases for admin CRUD and destructive tests. Never
exercise deletion against existing development/production records. Run from
`backend`: `.venv/bin/python manage.py check` and
`.venv/bin/python manage.py test --noinput`. Check migrations with
`.venv/bin/python manage.py makemigrations --check --dry-run`.
