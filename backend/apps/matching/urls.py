from django.urls import path

from .views import JobMatchingView, CandidateJobMatchListView


urlpatterns = [
    path(
        "generate/",
        JobMatchingView.as_view(),
        name="generate-job-match"
    ),
    path(
        "my-matches/",
        CandidateJobMatchListView.as_view(),
        name="candidate-job-matches"
    ),
]