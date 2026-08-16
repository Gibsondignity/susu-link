import uuid

import phonenumbers
from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.db import models

from apps.core.models import TimeStampedModel


class UserManager(BaseUserManager):
    def normalize_phone(self, phone_number):
        try:
            parsed = phonenumbers.parse(phone_number, "GH")
            if not phonenumbers.is_valid_number(parsed):
                return None
            return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
        except phonenumbers.NumberParseException:
            return None

    def create_user(self, phone_number, email=None, password=None, **extra_fields):
        if not phone_number:
            raise ValueError("Users must have a phone number.")
        normalized_phone = self.normalize_phone(phone_number)
        if not normalized_phone:
            raise ValueError("Invalid phone number.")
        email = self.normalize_email(email) if email else None
        user = self.model(phone_number=normalized_phone, email=email, **extra_fields)
        if password:
            user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, phone_number, email=None, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self.create_user(phone_number, email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin, TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    phone_number = models.CharField(max_length=20, unique=True, db_index=True)
    email = models.EmailField(blank=True, null=True, unique=True, db_index=True)
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    phone_verified = models.BooleanField(default=False)
    email_verified = models.BooleanField(default=False)
    last_login = models.DateTimeField(blank=True, null=True)

    objects = UserManager()

    USERNAME_FIELD = "phone_number"
    REQUIRED_FIELDS = ["email"]

    class Meta:
        db_table = "users"
        indexes = [
            models.Index(fields=["phone_number"]),
            models.Index(fields=["email"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return self.phone_number

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


class UserProfile(TimeStampedModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    date_of_birth = models.DateField(null=True, blank=True)
    region = models.CharField(max_length=100, blank=True)
    digital_address = models.CharField(max_length=100, blank=True)
    profile_photo = models.ImageField(upload_to="profiles/", null=True, blank=True)
    preferred_language = models.CharField(max_length=10, default="en")

    class Meta:
        db_table = "user_profiles"
        indexes = [
            models.Index(fields=["user"]),
        ]

    def __str__(self):
        return f"Profile for {self.user.phone_number}"


class IdentityVerification(TimeStampedModel):
    STATUS_CHOICES = [
        ("NOT_STARTED", "Not Started"),
        ("PENDING", "Pending"),
        ("VERIFIED", "Verified"),
        ("FAILED", "Failed"),
        ("REQUIRES_REVIEW", "Requires Review"),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="identity_verifications")
    provider = models.CharField(max_length=50, blank=True)
    verification_reference = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="NOT_STARTED")
    verified_name = models.CharField(max_length=255, blank=True)
    verification_method = models.CharField(max_length=50, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    failure_reason = models.TextField(blank=True)

    class Meta:
        db_table = "identity_verifications"
        indexes = [
            models.Index(fields=["user", "status"]),
        ]

    def __str__(self):
        return f"Identity verification for {self.user.phone_number} - {self.status}"


PROVIDER_CHOICES = [
    ("MTN_MOMO", "MTN Mobile Money"),
    ("TELECEL_CASH", "Telecel Cash"),
    ("AT_MONEY", "AirtelTigo Money"),
    ("BANK", "Bank"),
]


class PayoutAccount(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="payout_accounts")
    provider = models.CharField(max_length=20, choices=PROVIDER_CHOICES)
    account_number = models.CharField(max_length=100)
    account_name = models.CharField(max_length=255)
    is_verified = models.BooleanField(default=False)
    is_primary = models.BooleanField(default=False)
    verification_reference = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "payout_accounts"
        indexes = [
            models.Index(fields=["user", "is_primary"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=models.Q(is_primary=True),
                name="unique_primary_payout_account_per_user",
            )
        ]

    def __str__(self):
        return f"{self.provider} account for {self.user.phone_number}"
