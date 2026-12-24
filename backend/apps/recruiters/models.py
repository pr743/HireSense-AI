from django.conf import settings
from django.db import models


class RecruiterProfile(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recruiter_profile"
    )

    company_name = models.CharField(max_length=200)
    job_title = models.CharField(max_length=150, blank=True)
    company_website = models.URLField(blank=True)
    company_description = models.TextField(blank=True)
    company_location = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=20, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.company_name}"