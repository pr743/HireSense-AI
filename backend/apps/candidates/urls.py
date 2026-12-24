from django.urls import path
from .views import (
    CandidateProfileView,
    EducationListCreateView,
    ExperienceListCreateView,
    CandidateSkillListCreateView,
)

urlpatterns = [
    path('profile/', CandidateProfileView.as_view(), name='candidate-profile'),
    path('education/', EducationListCreateView.as_view(), name='education-list-create'),
    path('experience/', ExperienceListCreateView.as_view(), name='experience-list-create'),
    path('skills/', CandidateSkillListCreateView.as_view(), name='candidate-skill-list-create'),
]