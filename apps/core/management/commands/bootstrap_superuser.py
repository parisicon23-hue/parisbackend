import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.db import IntegrityError


class Command(BaseCommand):
    help = "Create the production superuser from the Django superuser environment variables."

    def handle(self, *args, **options):
        users = get_user_model().objects
        email = users.normalize_email(os.environ.get("DJANGO_SUPERUSER_EMAIL", ""))
        try:
            validate_email(email)
        except ValidationError as error:
            raise CommandError("Set DJANGO_SUPERUSER_EMAIL to a valid email address.") from error

        existing_accounts = users.filter(email__iexact=email)
        active_superusers = existing_accounts.filter(is_superuser=True, is_staff=True, is_active=True)
        if active_superusers.exists():
            self.stdout.write("The production superuser already exists.")
            return
        if existing_accounts.exists():
            raise CommandError("The configured email belongs to an account that is not an active superuser.")

        full_name = os.environ.get("DJANGO_SUPERUSER_FULL_NAME", "").strip()
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
        if not full_name or not password:
            raise CommandError("Set DJANGO_SUPERUSER_FULL_NAME and DJANGO_SUPERUSER_PASSWORD.")

        try:
            validate_password(password, user=users.model(email=email, full_name=full_name))
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from error

        try:
            users.create_superuser(email=email, full_name=full_name, password=password)
        except IntegrityError:
            if not active_superusers.exists():
                raise
            self.stdout.write("The production superuser already exists.")
            return

        self.stdout.write("Production superuser created.")
