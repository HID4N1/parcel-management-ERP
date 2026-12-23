from django.contrib.auth.models import AbstractUser
from django.db import models

from .managers import UserManager


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        AGENT = "AGENT", "Agent"
        DRIVER = "DRIVER", "Driver"

    username = None
    role = models.CharField(max_length=6, choices=Role.choices, default=Role.DRIVER)
    agency = models.ForeignKey("agencies.Agency", on_delete=models.PROTECT, null=True, blank=True, related_name="agents")
    is_partner = models.BooleanField(default=False)
    email = models.EmailField(unique=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    def clean(self):
        from django.core.exceptions import ValidationError
        super().clean()
        if self.role == self.Role.AGENT and not self.agency_id:
            raise ValidationError({"agency": "An agent must belong to an agency."})
        if self.role != self.Role.AGENT and self.agency_id:
            raise ValidationError({"agency": "Only agents may belong to an agency."})
        if self.is_partner and self.role != self.Role.AGENT:
            raise ValidationError({"is_partner": "Only agents may be partners."})

    def __str__(self):
        return self.email
