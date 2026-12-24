from django.contrib import admin
from .models import RecruiterProfile


@admin.register(RecruiterProfile)
class RecruiterProfileAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "company_name",
        "job_title",
        "company_location",
        "created_at",
    )

    search_fields = (
        "user__username",
        "user__email",
        "company_name",
    )

    list_filter = (
        "company_location",
    )