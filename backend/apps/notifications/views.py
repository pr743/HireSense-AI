
from django.contrib.auth import get_user_model # type: ignore
from django.db import transaction # type: ignore
from django.db.models import Q # type: ignore
from django.shortcuts import get_object_or_404 # type: ignore

from rest_framework import generics, status, serializers # type: ignore
from rest_framework.permissions import IsAuthenticated, BasePermission # type: ignore
from rest_framework.response import Response # type: ignore
from rest_framework.views import APIView # type: ignore

from drf_spectacular.utils import extend_schema # type: ignore

from .models import Notification
from .serializers import (
    NotificationSerializer,
    AdminSendNotificationSerializer,
    AdminBroadcastNotificationSerializer,
)

User = get_user_model()


class IsAdminUserRole(BasePermission):
    """Allow access only to authenticated ADMIN-role users."""

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and getattr(request.user, "role", None) == "ADMIN"
        )


class AdminNotificationSerializer(serializers.ModelSerializer):

    recipient_id = serializers.IntegerField(read_only=True)

    recipient_username = serializers.CharField(
        source="recipient.username",
        read_only=True
    )

    recipient_email = serializers.EmailField(
        source="recipient.email",
        read_only=True
    )

    recipient_role = serializers.CharField(
        source="recipient.role",
        read_only=True
    )

    class Meta:
        model = Notification
        fields = [
            "id",
            "recipient_id",
            "recipient_username",
            "recipient_email",
            "recipient_role",
            "title",
            "message",
            "notification_type",
            "is_read",
            "created_at",
        ]
        read_only_fields = fields


class AdminSendResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    notification = AdminNotificationSerializer()


class AdminBroadcastResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    recipient_role = serializers.CharField()
    sent_count = serializers.IntegerField()


class MarkAllReadResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    updated_count = serializers.IntegerField()


class MarkNotificationReadResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    notification = NotificationSerializer()


class MyNotificationsView(generics.ListAPIView):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Notification.objects.none()

        return Notification.objects.filter(
            recipient=self.request.user
        )


class MarkNotificationReadView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=None,
        responses={200: MarkNotificationReadResponseSerializer},
        description="Mark one of your notifications as read."
    )
    def patch(self, request, notification_id):
        notification = get_object_or_404(
            Notification,
            id=notification_id,
            recipient=request.user
        )

        if not notification.is_read:
            notification.is_read = True
            notification.save(update_fields=["is_read"])

        return Response(
            {
                "message": "Notification marked as read.",
                "notification": NotificationSerializer(
                    notification
                ).data
            },
            status=status.HTTP_200_OK
        )


class MarkAllNotificationsReadView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=None,
        responses={200: MarkAllReadResponseSerializer},
        description="Mark all your notifications as read."
    )
    def patch(self, request):
        updated_count = Notification.objects.filter(
            recipient=request.user,
            is_read=False
        ).update(is_read=True)

        return Response(
            {
                "message": "All notifications marked as read.",
                "updated_count": updated_count
            },
            status=status.HTTP_200_OK
        )


class AdminNotificationListView(generics.ListAPIView):
    serializer_class = AdminNotificationSerializer
    permission_classes = [IsAuthenticated, IsAdminUserRole]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Notification.objects.none()

        queryset = Notification.objects.select_related(
            "recipient"
        ).all()

        notification_type = self.request.query_params.get(
            "notification_type"
        )

        recipient_role = self.request.query_params.get(
            "recipient_role"
        )

        search = self.request.query_params.get("search")

        read_status = self.request.query_params.get("is_read")

        if notification_type:
            queryset = queryset.filter(
                notification_type=notification_type
            )

        if recipient_role:
            queryset = queryset.filter(
                recipient__role=recipient_role
            )

        if read_status in ["true", "false"]:
            queryset = queryset.filter(
                is_read=(read_status == "true")
            )

        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(message__icontains=search)
                | Q(recipient__username__icontains=search)
                | Q(recipient__email__icontains=search)
            )

        return queryset


class AdminSendNotificationView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUserRole]

    @extend_schema(
        request=AdminSendNotificationSerializer,
        responses={201: AdminSendResponseSerializer},
        description="Send a system notification to one user."
    )
    def post(self, request):
        serializer = AdminSendNotificationSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        recipient = get_object_or_404(
            User,
            id=serializer.validated_data["recipient_id"],
            is_active=True
        )

        notification = Notification.objects.create(
            recipient=recipient,
            title=serializer.validated_data["title"],
            message=serializer.validated_data["message"],
            notification_type=Notification.NotificationType.SYSTEM
        )

        return Response(
            {
                "message": "Notification sent successfully.",
                "notification": AdminNotificationSerializer(
                    notification
                ).data
            },
            status=status.HTTP_201_CREATED
        )


class AdminBroadcastNotificationView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUserRole]

    @extend_schema(
        request=AdminBroadcastNotificationSerializer,
        responses={201: AdminBroadcastResponseSerializer},
        description="Broadcast a system notification to users by role."
    )
    def post(self, request):
        serializer = AdminBroadcastNotificationSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        title = serializer.validated_data["title"]
        message = serializer.validated_data["message"]
        recipient_role = serializer.validated_data["recipient_role"]

        recipients = User.objects.filter(is_active=True)

        if recipient_role != "ALL":
            recipients = recipients.filter(role=recipient_role)

        with transaction.atomic():
            notifications = [
                Notification(
                    recipient_id=user_id,
                    title=title,
                    message=message,
                    notification_type=Notification.NotificationType.SYSTEM
                )
                for user_id in recipients.values_list("id", flat=True)
            ]

            created_notifications = Notification.objects.bulk_create(
                notifications
            )

        return Response(
            {
                "message": "Broadcast completed successfully.",
                "recipient_role": recipient_role,
                "sent_count": len(created_notifications)
            },
            status=status.HTTP_201_CREATED
        )
