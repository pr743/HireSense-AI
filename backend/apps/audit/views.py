
from rest_framework import generics # type: ignore
from rest_framework.permissions import IsAuthenticated, BasePermission # type: ignore

from .models import AuditLog
from .serializers import AuditLogSerializer


class IsAdminUserRole(BasePermission):
    """Allow access only to authenticated ADMIN-role users."""

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and getattr(request.user, "role", None) == "ADMIN"
        )


class AuditLogListView(generics.ListAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [
        IsAuthenticated,
        IsAdminUserRole,
    ]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return AuditLog.objects.none()

        return AuditLog.objects.select_related("user").all()
