from rest_framework import generics # type: ignore
from rest_framework.permissions import IsAuthenticated # type: ignore
from rest_framework.exceptions import PermissionDenied # type: ignore
from django.shortcuts import get_object_or_404 # type: ignore

from apps.accounts.models import User

from .models import RecruiterProfile
from .serializers import RecruiterProfileSerializer


class RecruiterProfileView(generics.RetrieveUpdateAPIView):

    serializer_class = RecruiterProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        user = self.request.user

        if user.role != User.Role.RECRUITER:
            raise PermissionDenied(
                "Only recruiters can access recruiter profiles."
            )

        return get_object_or_404(
            RecruiterProfile,
            user=user
        )