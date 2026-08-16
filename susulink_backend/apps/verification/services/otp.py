import hashlib
import logging
import random
import string
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from apps.verification.models import PhoneVerification

logger = logging.getLogger(__name__)


def _generate_otp(length=6):
    return "".join(random.choices(string.digits, k=length))


def _hash_otp(otp):
    return hashlib.sha256(otp.encode()).hexdigest()


def _is_dev():
    return settings.DEBUG


def request_otp(user, phone_number):
    otp = _generate_otp()
    otp_hash = _hash_otp(otp)
    expires_at = timezone.now() + timedelta(minutes=10)

    PhoneVerification.objects.filter(user=user, is_used=False).delete()
    verification = PhoneVerification.objects.create(
        user=user,
        phone_number=phone_number,
        otp_hash=otp_hash,
        expires_at=expires_at,
    )

    if _is_dev():
        logger.info("DEV OTP for %s: %s", phone_number, otp)

    return verification, otp


def verify_otp(user, phone_number, otp_code):
    try:
        verification = PhoneVerification.objects.get(
            user=user,
            phone_number=phone_number,
            is_used=False,
        )
    except PhoneVerification.DoesNotExist:
        return False, "No pending OTP found."

    if verification.is_expired():
        return False, "OTP has expired."

    if verification.attempt_count >= 5:
        verification.is_used = True
        verification.save()
        return False, "Too many attempts. Request a new OTP."

    if verification.otp_hash != _hash_otp(otp_code):
        verification.attempt_count += 1
        verification.save()
        return False, "Invalid OTP."

    verification.is_used = True
    verification.verified_at = timezone.now()
    verification.save()

    user.phone_verified = True
    user.save(update_fields=["phone_verified", "updated_at"])

    return True, "Phone number verified successfully."
