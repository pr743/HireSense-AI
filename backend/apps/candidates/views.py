
from rest_framework import generics # type: ignore
from rest_framework.permissions import IsAuthenticated # type: ignore
from rest_framework.exceptions import PermissionDenied # type: ignore

from apps.accounts.models import User

from .models import (
    CandidateProfile,
    Education,
    Experience,
    CandidateSkill,
)

from .serializers import (
    CandidateProfileSerializer,
    EducationSerializer,
    ExperienceSerializer,
    CandidateSkillSerializer,
)


def check_candidate_role(user):
    if getattr(user, "role", None) != User.Role.CANDIDATE:
        raise PermissionDenied(
            "Only candidates can access candidate profiles."
        )


def get_candidate_profile(user):
    check_candidate_role(user)

    profile, created = CandidateProfile.objects.get_or_create(
        user=user,
        defaults={
            "full_name": user.get_full_name() or user.username
        }
    )

    return profile


class CandidateProfileView(generics.RetrieveUpdateAPIView):

    serializer_class = CandidateProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return get_candidate_profile(self.request.user)


class EducationListCreateView(generics.ListCreateAPIView):

    serializer_class = EducationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        if getattr(self, "swagger_fake_view", False):
            return Education.objects.none()

        check_candidate_role(self.request.user)

        return Education.objects.filter(
            candidate__user=self.request.user
        )

    def perform_create(self, serializer):
        profile = get_candidate_profile(self.request.user)
        serializer.save(candidate=profile)


class ExperienceListCreateView(generics.ListCreateAPIView):

    serializer_class = ExperienceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        if getattr(self, "swagger_fake_view", False):
            return Experience.objects.none()

        check_candidate_role(self.request.user)

        return Experience.objects.filter(
            candidate__user=self.request.user
        )

    def perform_create(self, serializer):
        profile = get_candidate_profile(self.request.user)
        serializer.save(candidate=profile)


class CandidateSkillListCreateView(generics.ListCreateAPIView):

    serializer_class = CandidateSkillSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        if getattr(self, "swagger_fake_view", False):
            return CandidateSkill.objects.none()

        check_candidate_role(self.request.user)

        return CandidateSkill.objects.filter(
            candidate__user=self.request.user
        )

    def perform_create(self, serializer):
        profile = get_candidate_profile(self.request.user)
        serializer.save(candidate=profile)
