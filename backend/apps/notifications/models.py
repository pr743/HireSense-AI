
from django.conf import settings # type: ignore
from django.db import models # type: ignore


class Notification(models.Model):

    class NotificationType(models.TextChoices):
        APPLICATION_UPDATE = "APPLICATION_UPDATE", "Application Update"
        NEW_APPLICATION = "NEW_APPLICATION", "New Application"
        JOB_UPDATE = "JOB_UPDATE", "Job Update"
        SYSTEM = "SYSTEM", "System Notification"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications"
    )

    title = models.CharField(max_length=200)

    message = models.TextField()

    notification_type = models.CharField(
        max_length=30,
        choices=NotificationType.choices,
        default=NotificationType.SYSTEM
    )

    is_read = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.recipient.username}"

    class Meta:
        ordering = ["-created_at"]

        indexes = [
            models.Index(
                fields=["recipient", "is_read"],
                name="notif_recipient_read_idx"
            ),
        ]
