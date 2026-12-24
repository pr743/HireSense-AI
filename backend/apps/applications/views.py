
from django.db import transaction # type: ignore

from rest_framework import status # type: ignore
from rest_framework.permissions import IsAuthenticated # type: ignore
from rest_framework.response import Response # type: ignore
from rest_framework.views import APIView # type: ignore
from drf_spectacular.utils import extend_schema # type: ignore

from apps.accounts.models import User
from apps.notifications.models import Notification
from apps.audit.models import AuditLog

from .models import JobApplication
from .serializers import (
    JobApplicationCreateSerializer,
    JobApplicationSerializer,
    ApplicationStatusUpdateSerializer,
)


class ApplicationCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=JobApplicationCreateSerializer,
        responses={201: JobApplicationSerializer},
        description="Submit a job application as a candidate."
    )
    def post(self, request):
        if getattr(request.user, "role", None) != User.Role.CANDIDATE:
            return Response(
                {"error": "Only candidates can apply for jobs."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = JobApplicationCreateSerializer(
            data=request.data,
            context={"request": request}
        )

        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                application = serializer.save(candidate=request.user)

                Notification.objects.create(
                    recipient=application.job.recruiter,
                    title="New Job Application",
                    message=(
                        f"{request.user.username} applied for "
                        f"{application.job.title}."
                    ),
                    notification_type=(
                        Notification.NotificationType.NEW_APPLICATION
                    )
                )

                AuditLog.objects.create(
                    user=request.user,
                    action=AuditLog.ActionType.CREATE,
                    description="Candidate submitted a job application.",
                    model_name="JobApplication",
                    object_id=str(application.id),
                    ip_address=request.META.get("REMOTE_ADDR")
                )

        except Exception as error:
            from django.db import IntegrityError # type: ignore

            if isinstance(error, IntegrityError):
                return Response(
                    {"error": "You have already applied for this job."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            raise

        return Response(
            {
                "message": "Application submitted successfully.",
                "application": JobApplicationSerializer(application).data
            },
            status=status.HTTP_201_CREATED
        )


class MyApplicationsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: JobApplicationSerializer(many=True)},
        description="List applications belonging to the authenticated candidate."
    )
    def get(self, request):
        if getattr(request.user, "role", None) != User.Role.CANDIDATE:
            return Response(
                {"error": "Only candidates can view their applications."},
                status=status.HTTP_403_FORBIDDEN
            )

        applications = JobApplication.objects.filter(
            candidate=request.user
        ).select_related(
            "candidate", "job", "resume"
        )

        serializer = JobApplicationSerializer(
            applications,
            many=True
        )

        return Response(
            {
                "count": applications.count(),
                "results": serializer.data
            },
            status=status.HTTP_200_OK
        )


class ApplicationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: JobApplicationSerializer},
        description="Retrieve an application owned by the candidate."
    )
    def get(self, request, application_id):
        if getattr(request.user, "role", None) != User.Role.CANDIDATE:
            return Response(
                {"error": "Only candidates can view this application."},
                status=status.HTTP_403_FORBIDDEN
            )

        application = JobApplication.objects.filter(
            id=application_id,
            candidate=request.user
        ).select_related(
            "candidate", "job", "resume"
        ).first()

        if not application:
            return Response(
                {"error": "Application not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(
            JobApplicationSerializer(application).data,
            status=status.HTTP_200_OK
        )


class ApplicationWithdrawView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=None,
        responses={200: JobApplicationSerializer},
        description="Withdraw an application belonging to the candidate."
    )
    def patch(self, request, application_id):
        if getattr(request.user, "role", None) != User.Role.CANDIDATE:
            return Response(
                {"error": "Only candidates can withdraw applications."},
                status=status.HTTP_403_FORBIDDEN
            )

        with transaction.atomic():
            application = JobApplication.objects.select_for_update().filter(
                id=application_id,
                candidate=request.user
            ).first()

            if not application:
                return Response(
                    {"error": "Application not found."},
                    status=status.HTTP_404_NOT_FOUND
                )

            if application.status in [
                JobApplication.Status.INTERVIEW,
                JobApplication.Status.SELECTED,
                JobApplication.Status.REJECTED,
                JobApplication.Status.WITHDRAWN,
            ]:
                return Response(
                    {"error": "This application cannot be withdrawn."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            application.status = JobApplication.Status.WITHDRAWN
            application.save(update_fields=["status", "updated_at"])

            AuditLog.objects.create(
                user=request.user,
                action=AuditLog.ActionType.UPDATE,
                description="Candidate withdrew a job application.",
                model_name="JobApplication",
                object_id=str(application.id),
                ip_address=request.META.get("REMOTE_ADDR")
            )

        return Response(
            {
                "message": "Application withdrawn successfully.",
                "application": JobApplicationSerializer(application).data
            },
            status=status.HTTP_200_OK
        )


class RecruiterApplicationsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: JobApplicationSerializer(many=True)},
        description="List applications for jobs owned by the authenticated recruiter."
    )
    def get(self, request):
        if getattr(request.user, "role", None) != User.Role.RECRUITER:
            return Response(
                {"error": "Only recruiters can view received applications."},
                status=status.HTTP_403_FORBIDDEN
            )

        applications = JobApplication.objects.filter(
            job__recruiter=request.user
        ).select_related(
            "candidate", "job", "resume"
        )

        serializer = JobApplicationSerializer(
            applications,
            many=True
        )

        return Response(
            {
                "count": applications.count(),
                "results": serializer.data
            },
            status=status.HTTP_200_OK
        )


class RecruiterApplicationStatusView(APIView):
    permission_classes = [IsAuthenticated]

    ALLOWED_TRANSITIONS = {
        JobApplication.Status.APPLIED: [
            JobApplication.Status.UNDER_REVIEW,
            JobApplication.Status.SHORTLISTED,
            JobApplication.Status.REJECTED,
        ],
        JobApplication.Status.UNDER_REVIEW: [
            JobApplication.Status.SHORTLISTED,
            JobApplication.Status.REJECTED,
        ],
        JobApplication.Status.SHORTLISTED: [
            JobApplication.Status.INTERVIEW,
            JobApplication.Status.REJECTED,
        ],
        JobApplication.Status.INTERVIEW: [
            JobApplication.Status.SELECTED,
            JobApplication.Status.REJECTED,
        ],
    }

    @extend_schema(
        request=ApplicationStatusUpdateSerializer,
        responses={200: JobApplicationSerializer},
        description="Update the status of an application for a recruiter's own job."
    )
    def patch(self, request, application_id):
        if getattr(request.user, "role", None) != User.Role.RECRUITER:
            return Response(
                {"error": "Only recruiters can update application status."},
                status=status.HTTP_403_FORBIDDEN
            )

        status_serializer = ApplicationStatusUpdateSerializer(
            data=request.data
        )
        status_serializer.is_valid(raise_exception=True)

        new_status = status_serializer.validated_data["status"]

        with transaction.atomic():
            application = JobApplication.objects.select_for_update().filter(
                id=application_id,
                job__recruiter=request.user
            ).select_related(
                "candidate", "job", "resume"
            ).first()

            if not application:
                return Response(
                    {"error": "Application not found."},
                    status=status.HTTP_404_NOT_FOUND
                )

            allowed = self.ALLOWED_TRANSITIONS.get(
                application.status, []
            )

            if new_status not in allowed:
                return Response(
                    {
                        "error": (
                            f"Cannot change application status from "
                            f"{application.status} to {new_status}."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            old_status = application.status
            application.status = new_status
            application.save(update_fields=["status", "updated_at"])

            Notification.objects.create(
                recipient=application.candidate,
                title="Application Status Updated",
                message=(
                    f"Your application for {application.job.title} "
                    f"has changed from {old_status} to {new_status}."
                ),
                notification_type=(
                    Notification.NotificationType.APPLICATION_UPDATE
                )
            )

            AuditLog.objects.create(
                user=request.user,
                action=AuditLog.ActionType.UPDATE,
                description=(
                    f"Application status changed from "
                    f"{old_status} to {new_status}."
                ),
                model_name="JobApplication",
                object_id=str(application.id),
                ip_address=request.META.get("REMOTE_ADDR")
            )

        return Response(
            {
                "message": "Application status updated successfully.",
                "application": JobApplicationSerializer(application).data
            },
            status=status.HTTP_200_OK
        )
