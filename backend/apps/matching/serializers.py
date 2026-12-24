
from rest_framework import serializers # type: ignore

from apps.jobs.models import Job
from .models import JobMatch


class JobMatchRequestSerializer(serializers.Serializer):

    job_id = serializers.IntegerField(
        required=True,
        min_value=1,
        help_text="ID of the published job to match against."
    )

    def validate_job_id(self, value):
        if not Job.objects.filter(
            id=value,
            status=Job.Status.PUBLISHED
        ).exists():
            raise serializers.ValidationError(
                "The requested job does not exist or is not published."
            )

        return value


class JobMatchSerializer(serializers.ModelSerializer):

    job_title = serializers.CharField(
        source="job.title",
        read_only=True
    )

    company_name = serializers.CharField(
        source="job.company_name",
        read_only=True
    )

    resume_filename = serializers.CharField(
        source="resume.original_filename",
        read_only=True
    )

    class Meta:
        model = JobMatch

        fields = [
            "id",
            "resume",
            "resume_filename",
            "job",
            "job_title",
            "company_name",
            "overall_score",
            "skills_score",
            "experience_score",
            "education_score",
            "matched_skills",
            "missing_skills",
            "explanation",
            "created_at",
        ]

        read_only_fields = fields
