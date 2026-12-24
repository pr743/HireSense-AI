from django.urls import path # type: ignore

from .views import (
    JobListCreateView,
    JobDetailView,
    RecruiterJobListView,
)

urlpatterns = [
    path(
        "",
        JobListCreateView.as_view(),
        name="job-list-create",
    ),
    path(
        "recruiter/",
        RecruiterJobListView.as_view(),
        name="recruiter-job-list",
    ),
    path(
        "<int:pk>/",
        JobDetailView.as_view(),
        name="job-detail",
    ),
]
