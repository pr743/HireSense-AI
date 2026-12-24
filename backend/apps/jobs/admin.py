from django.contrib import admin
from .models import Job


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "company_name",
        "recruiter",
        "job_type",
        "experience_level",
        "status",
        "created_at",
    )

    search_fields = (
        "title",
        "company_name",
        "location",
        "description",
    )

    list_filter = (
        "job_type",
        "experience_level",
        "status",
        "created_at",
    )

    ordering = ("-created_at",)