import os

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.contrib.auth.password_validation import validate_password

from app.agencies.models import Agency
from app.users.models import User


class Command(BaseCommand):
    help = "Create or update dedicated development authentication smoke accounts."

    def add_arguments(self, parser):
        parser.add_argument("--admin-password")
        parser.add_argument("--agent-password")
        parser.add_argument("--driver-password")

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Smoke account seeding is forbidden outside development.")
        accounts = (("ADMIN", "smoke-admin@example.test"), ("AGENT", "smoke-agent@example.test"), ("DRIVER", "smoke-driver@example.test"))
        passwords = {}
        for role, email in accounts:
            password = options[f"{role.lower()}_password"] or os.getenv(f"SMOKE_{role}_PASSWORD")
            if not password:
                raise CommandError(f"Provide {role.lower()} password through an argument or SMOKE_{role}_PASSWORD.")
            existing = User.objects.filter(email=email).first()
            if existing and (existing.role != role or existing.first_name != f"Smoke {role.title()}" or existing.is_staff or existing.is_superuser):
                raise CommandError(f"Refusing to overwrite existing account {email}.")
            validate_password(password, existing)
            passwords[role] = password
        agency = Agency.objects.filter(name__in=("Smoke Agency", "Agence Smoke")).first()
        if agency is None:
            agency = Agency.objects.create(city="Smoke", country="MA", address="Smoke test agency", phone="+212612345678")
        for role, email in accounts:
            user, created = User.objects.get_or_create(email=email, defaults={"role": role, "first_name": f"Smoke {role.title()}", "agency": agency if role == "AGENT" else None})
            user.role = role
            user.agency = agency if role == "AGENT" else None
            user.is_partner = False
            user.is_active = True
            user.set_password(passwords[role])
            user.full_clean()
            user.save()
            self.stdout.write(f"{'Created' if created else 'Updated'} {email}")
