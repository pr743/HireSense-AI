from django.db.models import Q  # type: ignore

from rest_framework import generics  # type: ignore
from rest_framework.permissions import (  # type: ignore
    IsAuthenticated,
    BasePermission,
    SAFE_METHODS,
)

from .models import Job
from .serializers import JobSerializer


class IsRecruiterOrReadOnly(BasePermission):
    """
    Authenticated users can view published jobs.
    Only recruiters can create jobs.
    Recruiters can modify or delete only their own jobs.
    """

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True

        return (
            request.user.is_authenticated
            and getattr(request.user, "role", None) == "RECRUITER"
        )

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True

        return obj.recruiter_id == request.user.id


class IsRecruiter(BasePermission):
    """Allow access only to authenticated recruiters."""

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and getattr(request.user, "role", None) == "RECRUITER"
        )


class RecruiterJobListView(generics.ListAPIView):
    """
    Return only jobs owned by the authenticated recruiter.
    """

    serializer_class = JobSerializer
    permission_classes = [
        IsAuthenticated,
        IsRecruiter,
    ]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Job.objects.none()

        return Job.objects.filter(
            recruiter=self.request.user
        ).order_by("-created_at")


class JobListCreateView(generics.ListCreateAPIView):
    """
    List published jobs and the recruiter's own jobs.
    Recruiters can create new jobs.
    """

    serializer_class = JobSerializer
    permission_classes = [
        IsAuthenticated,
        IsRecruiterOrReadOnly,
    ]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Job.objects.none()

        return Job.objects.filter(
            Q(status=Job.Status.PUBLISHED)
            | Q(recruiter=self.request.user)
        ).distinct().order_by("-created_at")

    def perform_create(self, serializer):
        serializer.save(recruiter=self.request.user)


class JobDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update, or delete published jobs and the recruiter's own jobs.
    Modification and deletion are restricted to the owner.
    """

    serializer_class = JobSerializer
    permission_classes = [
        IsAuthenticated,
        IsRecruiterOrReadOnly,
    ]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Job.objects.none()

        return Job.objects.filter(
            Q(status=Job.Status.PUBLISHED)
            | Q(recruiter=self.request.user)
        ).distinct()
