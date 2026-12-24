from django.contrib.auth.models import AbstractUser # type: ignore
from django.db import models # type: ignore


class User(AbstractUser):

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        CANDIDATE = "CANDIDATE", "Candidate"
        RECRUITER = "RECRUITER", "Recruiter"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CANDIDATE
    )

    email = models.EmailField(
        unique=True
    )

    def __str__(self):
        return f"{self.username} ({self.role})"
