from django.contrib import admin
from .models import JobApplication


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):

    list_display = (
        "candidate",
        "job",
        "resume",
        "status",
        "applied_at",
    )

    search_fields = (
        "candidate__username",
        "candidate__email",
        "job__title",
        "resume__original_filename",
    )

    list_filter = (
        "status",
        "applied_at",
    )

    ordering = ("-applied_at",)