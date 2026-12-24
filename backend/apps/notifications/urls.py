
from django.urls import path # type: ignore

from .views import (
    MyNotificationsView,
    MarkNotificationReadView,
    MarkAllNotificationsReadView,
    AdminNotificationListView,
    AdminSendNotificationView,
    AdminBroadcastNotificationView,
)

urlpatterns = [
    # Personal notifications
    path(
        "",
        MyNotificationsView.as_view(),
        name="my-notifications"
    ),
    path(
        "mark-all-read/",
        MarkAllNotificationsReadView.as_view(),
        name="mark-all-notifications-read"
    ),
    path(
        "<int:notification_id>/mark-read/",
        MarkNotificationReadView.as_view(),
        name="mark-notification-read"
    ),

    # Admin notification management
    path(
        "admin/",
        AdminNotificationListView.as_view(),
        name="admin-notification-list"
    ),
    path(
        "admin/send/",
        AdminSendNotificationView.as_view(),
        name="admin-send-notification"
    ),
    path(
        "admin/broadcast/",
        AdminBroadcastNotificationView.as_view(),
        name="admin-broadcast-notification"
    ),
]
