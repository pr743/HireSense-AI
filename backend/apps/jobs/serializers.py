from rest_framework import serializers # type: ignore
from .models import Job


class JobSerializer(serializers.ModelSerializer):

    class Meta:
        model = Job
        fields = [
            'id',
            'recruiter',
            'title',
            'company_name',
            'location',
            'description',
            'responsibilities',
            'requirements',
            'qualifications',
            'job_type',
            'experience_level',
            'required_skills',
            'optional_skills',
            'salary_min',
            'salary_max',
            'application_deadline',
            'status',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'recruiter',
            'created_at',
            'updated_at',
        ]

    def validate(self, attrs):
        salary_min = attrs.get(
            'salary_min',
            getattr(self.instance, 'salary_min', None)
        )

        salary_max = attrs.get(
            'salary_max',
            getattr(self.instance, 'salary_max', None)
        )

        if (
            salary_min is not None
            and salary_max is not None
            and salary_min > salary_max
        ):
            raise serializers.ValidationError({
                'salary_max': (
                    'Maximum salary must be greater than or equal '
                    'to minimum salary.'
                )
            })

        return attrs
