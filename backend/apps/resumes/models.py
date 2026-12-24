
from django.conf import settings # type: ignore
from django.db import models # type: ignore

from .storage import PrivateResumeCloudinaryStorage


class Resume(models.Model):

    class Status(models.TextChoices):
        UPLOADED = "UPLOADED", "Uploaded"
        PROCESSING = "PROCESSING", "Processing"
        PROCESSED = "PROCESSED", "Processed"
        FAILED = "FAILED", "Failed"

    candidate = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="resumes",
    )

    title = models.CharField(
        max_length=200,
        blank=True,
    )

    file = models.FileField(
        upload_to="resumes/",
        storage=PrivateResumeCloudinaryStorage(),
    )

    original_filename = models.CharField(
        max_length=255,
    )

    file_type = models.CharField(
        max_length=20,
    )

    file_size = models.PositiveIntegerField()

    version = models.PositiveIntegerField(
        default=1,
    )

    is_active = models.BooleanField(
        default=True,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.UPLOADED,
    )

    uploaded_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    def __str__(self):
        return (
            f"{self.candidate.username} - "
            f"{self.original_filename}"
        )
