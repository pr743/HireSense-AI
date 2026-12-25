from rest_framework import serializers  # type: ignore

from .models import Resume


class ResumeSerializer(serializers.ModelSerializer):

    file = serializers.FileField(
        write_only=True,
        required=True
    )

    class Meta:
        model = Resume

        fields = [
            "id",
            "candidate",
            "title",
            "file",
            "original_filename",
            "file_type",
            "file_size",
            "version",
            "is_active",
            "status",
            "uploaded_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "candidate",
            "original_filename",
            "file_type",
            "file_size",
            "version",
            "is_active",
            "status",
            "uploaded_at",
            "updated_at",
        ]