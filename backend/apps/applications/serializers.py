
from django.utils import timezone # type: ignore

from rest_framework import serializers # type: ignore

from .models import JobApplication
from apps.jobs.models import Job
from apps.resumes.models import Resume


class JobApplicationCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = JobApplication
        fields = [
            "id",
            "job",
            "resume",
            "cover_letter",
            "status",
            "applied_at",
        ]
        read_only_fields = ["id", "status", "applied_at"]

    def validate_job(self, job):
        if job.status != Job.Status.PUBLISHED:
            raise serializers.ValidationError(
                "Applications are accepted only for published jobs."
            )

        if (
            job.application_deadline
            and job.application_deadline < timezone.localdate()
        ):
            raise serializers.ValidationError(
                "The application deadline for this job has passed."
            )

        return job

    def validate_resume(self, resume):
        request = self.context.get("request")

        if not request or resume.candidate != request.user:
            raise serializers.ValidationError(
                "You can only apply using your own resume."
            )

        if not resume.is_active:
            raise serializers.ValidationError(
                "Please select an active resume."
            )

        if resume.status != Resume.Status.PROCESSED:
            raise serializers.ValidationError(
                "Your resume must be processed before applying."
            )

        return resume

    def validate(self, attrs):
        request = self.context.get("request")
        job = attrs.get("job")

        if not request or not job:
            return attrs

        if JobApplication.objects.filter(
            candidate=request.user,
            job=job,
        ).exists():
            raise serializers.ValidationError(
                {"job": "You have already applied for this job."}
            )

        return attrs


class JobApplicationSerializer(serializers.ModelSerializer):

    job_title = serializers.CharField(
        source="job.title",
        read_only=True,
    )

    company_name = serializers.CharField(
        source="job.company_name",
        read_only=True,
    )

    candidate_name = serializers.CharField(
        source="candidate.username",
        read_only=True,
    )

    resume_filename = serializers.CharField(
        source="resume.original_filename",
        read_only=True,
    )

    class Meta:
        model = JobApplication
        fields = [
            "id",
            "candidate",
            "candidate_name",
            "job",
            "job_title",
            "company_name",
            "resume",
            "resume_filename",
            "status",
            "cover_letter",
            "applied_at",
            "updated_at",
        ]
        read_only_fields = fields


class ApplicationStatusUpdateSerializer(serializers.Serializer):

    status = serializers.ChoiceField(
        choices=[
            ("UNDER_REVIEW", "Under Review"),
            ("SHORTLISTED", "Shortlisted"),
            ("INTERVIEW", "Interview"),
            ("SELECTED", "Selected"),
            ("REJECTED", "Rejected"),
        ]
    )
