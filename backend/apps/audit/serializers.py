from rest_framework import serializers
from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    username = serializers.CharField(
        source="user.username",
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "user",
            "username",
            "action",
            "description",
            "model_name",
            "object_id",
            "ip_address",
            "created_at",
        ]
        read_only_fields = fields