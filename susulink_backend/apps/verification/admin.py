from django.contrib import admin

from apps.verification.models import PhoneVerification


@admin.register(PhoneVerification)
class PhoneVerificationAdmin(admin.ModelAdmin):
    list_display = ["user", "phone_number", "is_used", "attempt_count", "expires_at", "created_at"]
    search_fields = ["user__phone_number", "phone_number"]
    list_filter = ["is_used", "created_at"]
    readonly_fields = ["otp_hash", "created_at", "updated_at"]
