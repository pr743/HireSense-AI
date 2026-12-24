from django.contrib import admin
from .models import Resume


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):

    list_display = (
        "original_filename",
        "candidate",
        "file_type",
        "version",
        "is_active",
        "status",
        "uploaded_at",
    )

    search_fields = (
        "original_filename",
        "candidate__username",
        "candidate__email",
    )

    list_filter = (
        "file_type",
        "is_active",
        "status",
        "uploaded_at",
    )

    ordering = ("-uploaded_at",)