from django.contrib import admin
from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "action",
        "model_name",
        "object_id",
        "ip_address",
        "created_at",
    )

    search_fields = (
        "user__username",
        "description",
        "model_name",
        "object_id",
        "ip_address",
    )

    list_filter = (
        "action",
        "model_name",
        "created_at",
    )

    ordering = ("-created_at",)

    readonly_fields = (
        "user",
        "action",
        "description",
        "model_name",
        "object_id",
        "ip_address",
        "created_at",
    )