from rest_framework import serializers # type: ignore

from .models import RecruiterProfile


class RecruiterProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = RecruiterProfile

        fields = [
            "id",
            "user",
            "company_name",
            "job_title",
            "company_website",
            "company_description",
            "company_location",
            "phone",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "user",
            "created_at",
            "updated_at",
        ]