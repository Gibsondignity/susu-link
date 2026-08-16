from django.contrib import admin

from apps.support.models import SupportCase, SupportCaseMessage


@admin.register(SupportCase)
class SupportCaseAdmin(admin.ModelAdmin):
    list_display = ["reference", "user", "category", "status", "priority", "assigned_to", "created_at"]
    list_filter = ["category", "status", "priority", "created_at"]
    search_fields = ["reference", "subject", "description", "user__phone_number"]
    readonly_fields = ["id", "reference", "created_at", "updated_at"]


@admin.register(SupportCaseMessage)
class SupportCaseMessageAdmin(admin.ModelAdmin):
    list_display = ["id", "case", "sender", "is_staff_reply", "created_at"]
    list_filter = ["is_staff_reply", "created_at"]
    search_fields = ["message", "case__reference", "sender__phone_number"]
    readonly_fields = ["id", "created_at", "updated_at"]
