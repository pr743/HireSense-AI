
from django.urls import path # type: ignore

from .views import (
    ApplicationCreateView,
    MyApplicationsView,
    ApplicationDetailView,
    ApplicationWithdrawView,
    RecruiterApplicationsView,
    RecruiterApplicationStatusView,
)

urlpatterns = [
    path(
        "",
        ApplicationCreateView.as_view(),
        name="application-create",
    ),
    path(
        "my-applications/",
        MyApplicationsView.as_view(),
        name="my-applications",
    ),
    path(
        "<int:application_id>/",
        ApplicationDetailView.as_view(),
        name="application-detail",
    ),
    path(
        "<int:application_id>/withdraw/",
        ApplicationWithdrawView.as_view(),
        name="application-withdraw",
    ),
    path(
        "recruiter/",
        RecruiterApplicationsView.as_view(),
        name="recruiter-applications",
    ),
    path(
        "recruiter/<int:application_id>/status/",
        RecruiterApplicationStatusView.as_view(),
        name="recruiter-application-status",
    ),
]
