from rest_framework import serializers # type: ignore

from apps.skill_assessments.models import (
    SkillAssessment,
    AssessmentQuestion
)


class AssessmentQuestionSerializer(serializers.ModelSerializer):

    class Meta:
        model = AssessmentQuestion
        fields = [
            "id",
            "question_text",
            "question_type",
            "difficulty",
            "options",
            "points",
            "order"
        ]


class SkillAssessmentSerializer(serializers.ModelSerializer):

    questions = AssessmentQuestionSerializer(many=True, read_only=True)

    class Meta:
        model = SkillAssessment
        fields = [
            "id",
            "application",
            "candidate",
            "assigned_by",
            "skill_name",
            "total_questions",
            "duration_minutes",
            "started_at",
            "expires_at",
            "status",
            "questions",
            "created_at"
        ]
        read_only_fields = fields


class CreateSkillAssessmentSerializer(serializers.Serializer):

    application_id = serializers.IntegerField(min_value=1)

    skill_name = serializers.CharField(max_length=100)

    difficulty = serializers.ChoiceField(
        choices=["BEGINNER", "INTERMEDIATE", "ADVANCED"],
        default="BEGINNER"
    )

    question_count = serializers.IntegerField(
        min_value=1,
        max_value=20,
        default=5
    )


class SubmitAssessmentAnswerSerializer(serializers.Serializer):

    question_id = serializers.IntegerField(min_value=1)

    answer_text = serializers.CharField(
        allow_blank=False,
        trim_whitespace=True
    )


class AssessmentResultSerializer(serializers.ModelSerializer):

    class Meta:
        model = SkillAssessment
        fields = [
            "id",
            "application",
            "skill_name",
            "total_questions",
            "correct_answers",
            "score",
            "proficiency_level",
            "duration_minutes",
            "started_at",
            "expires_at",
            "status",
            "completed_at"
        ]
        read_only_fields = fields
