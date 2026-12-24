from django.contrib import admin
from .models import JobMatch


@admin.register(JobMatch)
class JobMatchAdmin(admin.ModelAdmin):

    list_display = (
        "resume",
        "job",
        "overall_score",
        "skills_score",
        "experience_score",
        "education_score",
        "created_at",
    )

    search_fields = (
        "resume__original_filename",
        "resume__candidate__username",
        "job__title",
    )

    list_filter = (
        "created_at",
    )

    ordering = ("-created_at",)