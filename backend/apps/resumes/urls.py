from django.urls import path # type: ignore

from .views import (
    ResumeListCreateView,
    ResumeDetailView,
    ResumeDownloadView,
)

urlpatterns = [
    path("", ResumeListCreateView.as_view(), name="resume-list-create"),
    path(
        "<int:pk>/download/",
        ResumeDownloadView.as_view(),
        name="resume-download",
    ),
    path("<int:pk>/", ResumeDetailView.as_view(), name="resume-detail"),
]