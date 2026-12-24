
from rest_framework import serializers # type: ignore
from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Notification
        fields = [
            "id",
            "title",
            "message",
            "notification_type",
            "is_read",
            "created_at",
        ]
        read_only_fields = fields


class AdminSendNotificationSerializer(serializers.Serializer):

    recipient_id = serializers.IntegerField(min_value=1)

    title = serializers.CharField(
        max_length=200,
        trim_whitespace=True
    )

    message = serializers.CharField(
        trim_whitespace=True
    )

    def validate_title(self, value):
        if not value.strip():
            raise serializers.ValidationError(
                "Notification title cannot be empty."
            )
        return value

    def validate_message(self, value):
        if not value.strip():
            raise serializers.ValidationError(
                "Notification message cannot be empty."
            )
        return value


class AdminBroadcastNotificationSerializer(serializers.Serializer):

    RECIPIENT_ROLES = [
        "ALL",
        "ADMIN",
        "CANDIDATE",
        "RECRUITER",
    ]

    title = serializers.CharField(
        max_length=200,
        trim_whitespace=True
    )

    message = serializers.CharField(
        trim_whitespace=True
    )

    recipient_role = serializers.ChoiceField(
        choices=RECIPIENT_ROLES
    )

    def validate_title(self, value):
        if not value.strip():
            raise serializers.ValidationError(
                "Notification title cannot be empty."
            )
        return value

    def validate_message(self, value):
        if not value.strip():
            raise serializers.ValidationError(
                "Notification message cannot be empty."
            )
        return value
