from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models

from apps.core.db import StoreModel


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("An email address is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", "super_admin")
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser, StoreModel):
    ROLE_CHOICES = [
        ("super_admin", "Super Administrator"),
        ("product_manager", "Product Manager"),
        ("sales", "Sales Representative"),
        ("content", "Content Manager"),
    ]

    username = None
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=150, blank=True)
    role = models.CharField(max_length=32, choices=ROLE_CHOICES, default="product_manager")
    phone = models.CharField(max_length=30, blank=True)
    avatar = models.ImageField(upload_to="staff/", null=True, blank=True)
    is_active = models.BooleanField(default=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    objects = UserManager()

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self):
        return self.full_name or self.email
