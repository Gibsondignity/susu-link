from django.contrib import admin

from apps.accounts.models import IdentityVerification, PayoutAccount, User, UserProfile


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ["phone_number", "email", "first_name", "last_name", "is_active", "phone_verified", "created_at"]
    search_fields = ["phone_number", "email", "first_name", "last_name"]
    list_filter = ["is_active", "phone_verified", "is_staff", "created_at"]
    readonly_fields = ["created_at", "updated_at", "last_login"]


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "region", "preferred_language", "created_at"]
    search_fields = ["user__phone_number", "user__email", "region"]
    list_filter = ["preferred_language", "created_at"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(IdentityVerification)
class IdentityVerificationAdmin(admin.ModelAdmin):
    list_display = ["user", "provider", "status", "verified_at", "created_at"]
    search_fields = ["user__phone_number", "verification_reference"]
    list_filter = ["status", "provider", "created_at"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(PayoutAccount)
class PayoutAccountAdmin(admin.ModelAdmin):
    list_display = ["user", "provider", "masked_account_number", "is_verified", "is_primary", "created_at"]
    search_fields = ["user__phone_number", "account_number", "account_name"]
    list_filter = ["provider", "is_verified", "is_primary", "created_at"]
    readonly_fields = ["created_at", "updated_at"]

    def masked_account_number(self, obj):
        number = obj.account_number
        if len(number) <= 6:
            return number
        return f"{number[:3]} XXX {number[-4:]}"
    masked_account_number.short_description = "Account Number"
