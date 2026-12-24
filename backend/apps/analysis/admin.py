from django.contrib import admin
from .models import ResumeAnalysis


@admin.register(ResumeAnalysis)
class ResumeAnalysisAdmin(admin.ModelAdmin):

    list_display = (
        "resume",
        "quality_score",
        "status",
        "analyzed_at",
        "created_at",
    )

    search_fields = (
        "resume__original_filename",
        "resume__candidate__username",
    )

    list_filter = (
        "status",
        "analyzed_at",
        "created_at",
    )

    ordering = ("-created_at",)