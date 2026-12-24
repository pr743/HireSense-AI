from django.contrib import admin
from .models import (
    CandidateProfile,
    Education,
    Experience,
    CandidateSkill,
)


@admin.register(CandidateProfile)
class CandidateProfileAdmin(admin.ModelAdmin):

    list_display = (
        "full_name",
        "user",
        "location",
        "professional_title",
    )

    search_fields = (
        "full_name",
        "user__username",
        "user__email",
    )

    list_filter = (
        "location",
    )


@admin.register(Education)
class EducationAdmin(admin.ModelAdmin):

    list_display = (
        "candidate",
        "institution",
        "degree",
        "field_of_study",
    )

    search_fields = (
        "institution",
        "degree",
        "field_of_study",
    )


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):

    list_display = (
        "candidate",
        "company",
        "job_title",
        "employment_type",
    )

    search_fields = (
        "company",
        "job_title",
    )


@admin.register(CandidateSkill)
class CandidateSkillAdmin(admin.ModelAdmin):

    list_display = (
        "candidate",
        "skill_name",
        "proficiency",
        "years_of_experience",
    )

    search_fields = (
        "skill_name",
    )

    list_filter = (
        "proficiency",
    )