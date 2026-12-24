
from rest_framework import serializers # type: ignore

from .models import (
    CandidateProfile,
    Education,
    Experience,
    CandidateSkill,
)


class CandidateProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = CandidateProfile

        fields = [
            "id",
            "user",
            "full_name",
            "phone",
            "location",
            "professional_title",
            "bio",
            "linkedin_url",
            "portfolio_url",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "user",
            "created_at",
            "updated_at",
        ]


class EducationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Education

        fields = [
            "id",
            "candidate",
            "institution",
            "degree",
            "field_of_study",
            "start_date",
            "end_date",
            "is_current",
        ]

        read_only_fields = [
            "id",
            "candidate",
        ]


class ExperienceSerializer(serializers.ModelSerializer):

    class Meta:
        model = Experience

        fields = [
            "id",
            "candidate",
            "company",
            "job_title",
            "employment_type",
            "description",
            "start_date",
            "end_date",
            "is_current",
        ]

        read_only_fields = [
            "id",
            "candidate",
        ]


class CandidateSkillSerializer(serializers.ModelSerializer):

    class Meta:
        model = CandidateSkill

        fields = [
            "id",
            "candidate",
            "skill_name",
            "proficiency",
            "years_of_experience",
        ]

        read_only_fields = [
            "id",
            "candidate",
        ]
