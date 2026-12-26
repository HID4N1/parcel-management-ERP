from django.core.management.base import BaseCommand
from app.shipments.services import clean_temporary_uploads


class Command(BaseCommand):
    help = 'Remove expired unattached parcel images; attached evidence is always retained.'

    def handle(self, *args, **options):
        self.stdout.write(f'{clean_temporary_uploads()} temporary images removed.')
