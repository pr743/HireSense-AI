from django.utils import timezone  # type: ignore

from rest_framework import generics  # type: ignore
from rest_framework.permissions import IsAuthenticated  # type: ignore
from rest_framework.exceptions import PermissionDenied  # type: ignore

from .models import ResumeAnalysis
from .serializers import ResumeAnalysisSerializer
from .services import (
    extract_resume_text,
    extract_skills,
    extract_education,
    extract_experience,
    calculate_quality_score,
    generate_improvement_suggestions,
)


class ResumeAnalysisListCreateView(generics.ListCreateAPIView):
    serializer_class = ResumeAnalysisSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return ResumeAnalysis.objects.none()

        return ResumeAnalysis.objects.filter(
            resume__candidate=self.request.user
        ).order_by('-created_at')

    def perform_create(self, serializer):
        resume = serializer.validated_data['resume']

        if resume.candidate != self.request.user:
            raise PermissionDenied(
                'You can only analyze your own resumes.'
            )

        analysis = serializer.save(
            status=ResumeAnalysis.Status.PROCESSING
        )

        resume.status = resume.Status.PROCESSING
        resume.save(update_fields=['status'])

        try:
            resume.file.open('rb')

            try:
                file_content = resume.file.read()
            finally:
                resume.file.close()

            extracted_text = extract_resume_text(
                file_content,
                resume.file_type
            )

            if not extracted_text:
                raise ValueError(
                    'No readable text found in the resume.'
                )

            extracted_skills = extract_skills(extracted_text)
            extracted_education = extract_education(extracted_text)
            extracted_experience = extract_experience(extracted_text)

            quality_score = calculate_quality_score(
                extracted_text,
                extracted_skills,
                extracted_education,
                extracted_experience
            )

            improvement_suggestions = generate_improvement_suggestions(
                extracted_text,
                extracted_skills,
                extracted_education,
                extracted_experience
            )

            analysis.extracted_text = extracted_text
            analysis.extracted_skills = extracted_skills
            analysis.extracted_education = extracted_education
            analysis.extracted_experience = extracted_experience
            analysis.quality_score = quality_score
            analysis.improvement_suggestions = improvement_suggestions
            analysis.status = ResumeAnalysis.Status.COMPLETED
            analysis.analyzed_at = timezone.now()
            analysis.error_message = ''

            analysis.save()

            resume.status = resume.Status.PROCESSED
            resume.save(update_fields=['status'])

        except Exception as error:
            analysis.status = ResumeAnalysis.Status.FAILED
            analysis.error_message = str(error)
            analysis.save()

            resume.status = resume.Status.FAILED
            resume.save(update_fields=['status'])


class ResumeAnalysisDetailView(generics.RetrieveAPIView):
    serializer_class = ResumeAnalysisSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return ResumeAnalysis.objects.none()

        return ResumeAnalysis.objects.filter(
            resume__candidate=self.request.user
        )
