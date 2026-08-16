from django.conf import settings
from django.core.management.base import BaseCommand

from apps.accounts.models import User


class Command(BaseCommand):
    help = "Seed development data. Only works in DEBUG mode."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            self.stderr.write(self.style.ERROR("This command can only be run in DEBUG mode."))
            return

        users = [
            {"phone_number": "+233241234567", "first_name": "Kwame", "last_name": "Asante", "email": "kwame@example.com", "password": "StrongPassword123!"},
            {"phone_number": "+233251234567", "first_name": "Ama", "last_name": "Mensah", "email": "ama@example.com", "password": "StrongPassword123!"},
            {"phone_number": "+233261234567", "first_name": "Akosua", "last_name": "Owusu", "email": "akosua@example.com", "password": "StrongPassword123!"},
        ]

        for data in users:
            if not User.objects.filter(phone_number=data["phone_number"]).exists():
                User.objects.create_user(**data)
                self.stdout.write(self.style.SUCCESS(f"Created user: {data['phone_number']}"))
            else:
                self.stdout.write(self.style.WARNING(f"User already exists: {data['phone_number']}"))
