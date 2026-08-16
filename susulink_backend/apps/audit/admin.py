from django.contrib import admin

from apps.audit.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ["actor", "action", "resource_type", "resource_id", "created_at"]
    search_fields = ["action", "resource_type", "resource_id", "actor__phone_number"]
    list_filter = ["action", "resource_type", "created_at"]
    readonly_fields = ["actor", "action", "resource_type", "resource_id", "ip_address", "user_agent", "metadata", "created_at", "updated_at"]
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
