
import logging

from django.db import DatabaseError # type: ignore
from django.shortcuts import get_object_or_404 # type: ignore

from rest_framework import serializers, status # type: ignore
from rest_framework.permissions import IsAuthenticated # type: ignore
from rest_framework.response import Response # type: ignore
from rest_framework.views import APIView # type: ignore

from drf_spectacular.utils import extend_schema # type: ignore

from apps.accounts.models import User
from apps.resumes.models import Resume
from apps.analysis.models import ResumeAnalysis
from apps.jobs.models import Job

from .models import JobMatch
from .serializers import (
    JobMatchSerializer,
    JobMatchRequestSerializer,
)

from .services import generate_job_match


logger = logging.getLogger(__name__)


class JobMatchResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    match = JobMatchSerializer()


class CandidateJobMatchListResponseSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    results = JobMatchSerializer(many=True)


class JobMatchingView(APIView):

    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=JobMatchRequestSerializer,
        responses={
            200: JobMatchResponseSerializer,
            400: None,
            403: None,
            404: None,
            500: None,
        },
        description=(
            "Generate a job match using the candidate's latest "
            "active, processed resume and a published job."
        ),
    )
    def post(self, request):

        if getattr(request.user, "role", None) != User.Role.CANDIDATE:
            return Response(
                {"error": "Only candidates can generate job matches."},
                status=status.HTTP_403_FORBIDDEN
            )

        request_serializer = JobMatchRequestSerializer(
            data=request.data
        )

        request_serializer.is_valid(raise_exception=True)

        job_id = request_serializer.validated_data["job_id"]

        job = get_object_or_404(
            Job,
            id=job_id,
            status=Job.Status.PUBLISHED
        )

        resume = Resume.objects.filter(
            candidate=request.user,
            is_active=True,
            status=Resume.Status.PROCESSED
        ).order_by("-uploaded_at").first()

        if not resume:
            return Response(
                {
                    "error": (
                        "No active processed resume found. "
                        "Please upload and analyze your resume first."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        analysis = ResumeAnalysis.objects.filter(
            resume=resume,
            status=ResumeAnalysis.Status.COMPLETED
        ).order_by("-created_at").first()

        if not analysis:
            return Response(
                {
                    "error": (
                        "No completed resume analysis found. "
                        "Please analyze your resume first."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            match = generate_job_match(
                resume=resume,
                job=job,
                analysis=analysis
            )

        except ValueError as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )

        except (DatabaseError, ArithmeticError):
            logger.exception(
                "Database or calculation error during job matching."
            )

            return Response(
                {"error": "Unable to generate job match."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        except Exception:
            logger.exception(
                "Unexpected error during job matching."
            )

            return Response(
                {"error": "An unexpected error occurred."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        serializer = JobMatchSerializer(match)

        return Response(
            {
                "message": "Job match generated successfully.",
                "match": serializer.data
            },
            status=status.HTTP_200_OK
        )


class CandidateJobMatchListView(APIView):

    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={
            200: CandidateJobMatchListResponseSerializer
        },
        description=(
            "Retrieve all job matches belonging to "
            "the authenticated candidate."
        )
    )
    def get(self, request):

        if getattr(request.user, "role", None) != User.Role.CANDIDATE:
            return Response(
                {"error": "Only candidates can view their job matches."},
                status=status.HTTP_403_FORBIDDEN
            )

        matches = JobMatch.objects.filter(
            resume__candidate=request.user
        ).select_related(
            "resume",
            "job"
        ).order_by("-created_at")

        serializer = JobMatchSerializer(
            matches,
            many=True
        )

        return Response(
            {
                "count": len(serializer.data),
                "results": serializer.data
            },
            status=status.HTTP_200_OK
        )
