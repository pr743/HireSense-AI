
from django.db import models
from apps.resumes.models import Resume


class ResumeAnalysis(models.Model):

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PROCESSING = "PROCESSING", "Processing"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

   
    resume = models.ForeignKey(
        Resume,
        on_delete=models.CASCADE,
        related_name="analyses"
    )

    
    extracted_text = models.TextField(blank=True)

    extracted_skills = models.JSONField(default=list)

    extracted_education = models.JSONField(default=list)

    extracted_experience = models.JSONField(default=list)
    extracted_entities = models.JSONField(default=list)

  
    quality_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True
    )

    improvement_suggestions = models.JSONField(default=list)

    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )

    error_message = models.TextField(blank=True)

    analyzed_at = models.DateTimeField(
        null=True,
        blank=True
    )

   
    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return (
            f"Analysis - {self.resume.original_filename} "
            f"(ID: {self.id})"
        )
