
from rest_framework import serializers  # type: ignore
from .models import ResumeAnalysis


class ResumeAnalysisSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResumeAnalysis

        fields = [
            "id",
            "resume",
            "extracted_skills",
            "extracted_education",
            "extracted_experience",
            "quality_score",
            "improvement_suggestions",
            "status",
            "analyzed_at",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "extracted_skills",
            "extracted_education",
            "extracted_experience",
            "quality_score",
            "improvement_suggestions",
            "status",
            "analyzed_at",
            "created_at",
            "updated_at",
        ]
