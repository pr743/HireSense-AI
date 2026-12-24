from pathlib import Path

from django.http import FileResponse # type: ignore
from django.shortcuts import get_object_or_404 # type: ignore

from rest_framework import generics # type: ignore
from rest_framework.permissions import IsAuthenticated # type: ignore
from rest_framework.parsers import MultiPartParser, FormParser # type: ignore
from rest_framework.exceptions import ValidationError, PermissionDenied # type: ignore
from rest_framework.views import APIView # type: ignore
from drf_spectacular.utils import extend_schema
from .models import Resume
from .serializers import ResumeSerializer


class ResumeListCreateView(generics.ListCreateAPIView):

    serializer_class = ResumeSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):

        if getattr(self, "swagger_fake_view", False):
            return Resume.objects.none()

        user = self.request.user

        if getattr(user, "role", None) == "RECRUITER":
            return Resume.objects.filter(
                applications__job__recruiter=user
            ).distinct()

        return Resume.objects.filter(candidate=user)

    def perform_create(self, serializer):

        uploaded_file = self.request.FILES.get("file")

        if not uploaded_file:
            raise ValidationError({
                "file": "Resume file is required."
            })

        extension = Path(uploaded_file.name).suffix.lower()

        if extension not in [".pdf", ".docx"]:
            raise ValidationError({
                "file": "Only PDF and DOCX files are allowed."
            })

        if uploaded_file.size > 5 * 1024 * 1024:
            raise ValidationError({
                "file": "File size must not exceed 5 MB."
            })

        serializer.save(
            candidate=self.request.user,
            original_filename=uploaded_file.name,
            file_type=extension.replace(".", ""),
            file_size=uploaded_file.size
        )


class ResumeDetailView(generics.RetrieveDestroyAPIView):

    serializer_class = ResumeSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        if getattr(self, "swagger_fake_view", False):
            return Resume.objects.none()

        user = self.request.user

        if getattr(user, "role", None) == "RECRUITER":
            return Resume.objects.filter(
                applications__job__recruiter=user
            ).distinct()

        return Resume.objects.filter(candidate=user)

    def perform_destroy(self, instance):

        if instance.candidate != self.request.user:
            raise PermissionDenied(
                "Recruiters cannot delete candidate resumes."
            )

        if instance.file:
            instance.file.delete(save=False)

        instance.delete()



@extend_schema(
    operation_id="download_resume",
    summary="Download a resume",
    description=(
        "Downloads a resume file. Candidates can download their own "
        "resumes. Recruiters can download resumes belonging to "
        "applicants for their jobs."
    ),
    responses={
        200: {
            "type": "string",
            "format": "binary",
            "description": "Resume file download.",
        },
        401: {"description": "Authentication required."},
        404: {"description": "Resume not found."},
    },
)

class ResumeDownloadView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        user = request.user

        if getattr(user, "role", None) == "RECRUITER":
            queryset = Resume.objects.filter(
                applications__job__recruiter=user
            ).distinct()
        else:
            queryset = Resume.objects.filter(candidate=user)

        resume = get_object_or_404(queryset, pk=pk)

        if not resume.file:
            raise ValidationError(
                "Resume file is unavailable."
            )

        file_object = resume.file.open("rb")

        content_types = {
            "pdf": "application/pdf",
            "docx": (
                "application/vnd.openxmlformats-officedocument."
                "wordprocessingml.document"
            ),
        }

        response = FileResponse(
            file_object,
            as_attachment=True,
            filename=resume.original_filename,
            content_type=content_types.get(
                resume.file_type.lower(),
                "application/octet-stream",
            ),
        )

        response["Cache-Control"] = "private, no-store"

        return response



