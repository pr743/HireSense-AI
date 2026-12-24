
from django.db import models # type: ignore
from django.db.models import Q # type: ignore

from apps.resumes.models import Resume
from apps.jobs.models import Job


class JobMatch(models.Model):

    resume = models.ForeignKey(
        Resume,
        on_delete=models.CASCADE,
        related_name="job_matches"
    )

    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name="candidate_matches"
    )

    overall_score = models.DecimalField(
        max_digits=5,
        decimal_places=2
    )

    skills_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True
    )

    experience_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True
    )

    education_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True
    )

    matched_skills = models.JSONField(default=list)

    missing_skills = models.JSONField(default=list)

    explanation = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["resume", "job"],
                name="unique_resume_job_match"
            ),
            models.CheckConstraint(
                condition=(
                    Q(overall_score__gte=0)
                    & Q(overall_score__lte=100)
                ),
                name="match_overall_score_range"
            ),
            models.CheckConstraint(
                condition=(
                    Q(skills_score__isnull=True)
                    | (
                        Q(skills_score__gte=0)
                        & Q(skills_score__lte=100)
                    )
                ),
                name="match_skills_score_range"
            ),
            models.CheckConstraint(
                condition=(
                    Q(experience_score__isnull=True)
                    | (
                        Q(experience_score__gte=0)
                        & Q(experience_score__lte=100)
                    )
                ),
                name="match_experience_score_range"
            ),
            models.CheckConstraint(
                condition=(
                    Q(education_score__isnull=True)
                    | (
                        Q(education_score__gte=0)
                        & Q(education_score__lte=100)
                    )
                ),
                name="match_education_score_range"
            ),
        ]

        indexes = [
            models.Index(
                fields=["resume", "-overall_score"],
                name="match_resume_score_idx"
            ),
        ]

        ordering = ["-overall_score"]

    def __str__(self):
        return (
            f"{self.resume.original_filename} - "
            f"{self.job.title} ({self.overall_score}%)"
        )
