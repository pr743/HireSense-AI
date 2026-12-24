
from django.conf import settings # type: ignore
from django.db import models # type: ignore

from apps.applications.models import JobApplication


class SkillAssessment(models.Model):

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    application = models.ForeignKey(
        JobApplication,
        on_delete=models.CASCADE,
        related_name="skill_assessments",
        null=True,
        blank=True
    )

    candidate = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="skill_assessments"
    )

    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_skill_assessments"
    )

    skill_name = models.CharField(max_length=100)

    total_questions = models.PositiveIntegerField(default=0)

    correct_answers = models.PositiveIntegerField(default=0)

    score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )

    proficiency_level = models.CharField(
        max_length=30,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )

    duration_minutes = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    started_at = models.DateTimeField(
        null=True,
        blank=True
    )

    expires_at = models.DateTimeField(
        null=True,
        blank=True
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.candidate.username} - {self.skill_name}"


class AssessmentQuestion(models.Model):

    class QuestionType(models.TextChoices):
        MCQ = "MCQ", "Multiple Choice"
        CODING = "CODING", "Coding"
        TEXT = "TEXT", "Written Answer"

    assessment = models.ForeignKey(
        SkillAssessment,
        on_delete=models.CASCADE,
        related_name="questions"
    )

    question_text = models.TextField()

    question_type = models.CharField(
        max_length=20,
        choices=QuestionType.choices
    )

    difficulty = models.CharField(
        max_length=20,
        default="BEGINNER"
    )

    options = models.JSONField(default=list, blank=True)

    correct_answer = models.TextField(blank=True)

    explanation = models.TextField(blank=True)

    test_cases = models.JSONField(default=list, blank=True)

    points = models.PositiveIntegerField(default=10)

    order = models.PositiveIntegerField(default=1)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.assessment.skill_name} - Question {self.order}"


class AssessmentAnswer(models.Model):

    assessment = models.ForeignKey(
        SkillAssessment,
        on_delete=models.CASCADE,
        related_name="answers"
    )

    question = models.ForeignKey(
        AssessmentQuestion,
        on_delete=models.CASCADE,
        related_name="answers"
    )

    answer_text = models.TextField(blank=True)

    is_correct = models.BooleanField(
        null=True,
        blank=True
    )

    marks_obtained = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )

    feedback = models.TextField(blank=True)

    submitted_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["assessment", "question"],
                name="unique_answer_per_assessment_question"
            )
        ]

    def __str__(self):
        return f"Answer - {self.question.id}"
