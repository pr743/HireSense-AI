
from django.urls import path # type: ignore

from apps.skill_assessments.views import (
    CreateSkillAssessmentView,
    MySkillAssessmentsView,
    StartSkillAssessmentView,
    SubmitAssessmentAnswerView,
    AssessmentResultView,
    RecruiterApplicationAssessmentResultsView,
)

urlpatterns = [
    path(
        "create/",
        CreateSkillAssessmentView.as_view(),
        name="create-skill-assessment",
    ),
    path(
        "my-assessments/",
        MySkillAssessmentsView.as_view(),
        name="my-skill-assessments",
    ),
    path(
        "recruiter/application/<int:application_id>/",
        RecruiterApplicationAssessmentResultsView.as_view(),
        name="recruiter-application-assessment-results",
    ),
    path(
        "<int:assessment_id>/start/",
        StartSkillAssessmentView.as_view(),
        name="start-skill-assessment",
    ),
    path(
        "<int:assessment_id>/submit-answer/",
        SubmitAssessmentAnswerView.as_view(),
        name="submit-assessment-answer",
    ),
    path(
        "<int:assessment_id>/result/",
        AssessmentResultView.as_view(),
        name="assessment-result",
    ),
]
