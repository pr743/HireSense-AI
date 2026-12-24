
import json
import os

from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.utils import timezone # type: ignore
from django.core.exceptions import ImproperlyConfigured # type: ignore
from django.db import transaction # type: ignore

from google import genai

from apps.skill_assessments.models import (
    SkillAssessment,
    AssessmentQuestion,
    AssessmentAnswer
)


TIME_PER_QUESTION = {
    "BEGINNER": 1,
    "INTERMEDIATE": 2,
    "ADVANCED": 3
}


def calculate_assessment_duration(difficulty, question_count):
    difficulty = difficulty.upper()

    if difficulty not in TIME_PER_QUESTION:
        raise ValueError("Invalid difficulty level.")

    return TIME_PER_QUESTION[difficulty] * question_count


def generate_skill_questions(
    skill_name,
    difficulty="BEGINNER",
    question_count=5
):
    if not isinstance(skill_name, str):
        raise ValueError("Skill name must be text.")

    skill_name = skill_name.strip()

    if not skill_name:
        raise ValueError("Skill name is required.")

    if not isinstance(difficulty, str):
        raise ValueError("Difficulty must be text.")

    difficulty = difficulty.upper()

    allowed_difficulties = [
        "BEGINNER",
        "INTERMEDIATE",
        "ADVANCED"
    ]

    if difficulty not in allowed_difficulties:
        raise ValueError("Invalid difficulty level.")

    if (
        isinstance(question_count, bool)
        or not isinstance(question_count, int)
        or not 1 <= question_count <= 20
    ):
        raise ValueError("Question count must be between 1 and 20.")

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ImproperlyConfigured(
            "GEMINI_API_KEY is missing from the environment."
        )

    client = genai.Client(api_key=api_key)

    model_name = os.getenv(
        "GEMINI_MODEL",
        "gemini-3.8-flash"
    )

    response_schema = {
        "type": "OBJECT",
        "properties": {
            "questions": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "question_text": {"type": "STRING"},
                        "question_type": {
                            "type": "STRING",
                            "enum": ["MCQ"]
                        },
                        "difficulty": {
                            "type": "STRING",
                            "enum": allowed_difficulties
                        },
                        "options": {
                            "type": "ARRAY",
                            "items": {"type": "STRING"}
                        },
                        "correct_answer": {"type": "STRING"},
                        "explanation": {"type": "STRING"}
                    },
                    "required": [
                        "question_text",
                        "question_type",
                        "difficulty",
                        "options",
                        "correct_answer",
                        "explanation"
                    ]
                }
            }
        },
        "required": ["questions"]
    }

    prompt = f"""
    You are a professional technical skill assessment question generator.

    Generate exactly {question_count} original multiple-choice questions.

    Skill: {skill_name}
    Difficulty: {difficulty}

    Requirements:
    1. Test genuine practical understanding.
    2. Avoid ambiguous questions.
    3. Provide exactly four distinct options.
    4. Only one option must be correct.
    5. The correct_answer must exactly match one option.
    6. Provide a technically accurate explanation.
    7. Avoid duplicate questions.
    8. Do not ask questions unrelated to the requested skill.
    9. Do not include the answer in the question text.
    """

    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": response_schema
        }
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response.")

    try:
        result = json.loads(response.text)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "Gemini returned invalid JSON."
        ) from exc

    questions = result.get("questions")

    if not isinstance(questions, list):
        raise ValueError("Invalid question response.")

    if len(questions) != question_count:
        raise ValueError(
            f"Expected {question_count} questions, "
            f"but received {len(questions)}."
        )

    validated_questions = []

    for question in questions:

        if not isinstance(question, dict):
            raise ValueError("Invalid question format.")

        question_text = question.get("question_text")
        options = question.get("options")
        correct_answer = question.get("correct_answer")
        explanation = question.get("explanation")

        if not isinstance(question_text, str) or not question_text.strip():
            raise ValueError("A question has empty text.")

        if not isinstance(options, list) or len(options) != 4:
            raise ValueError(
                "Every MCQ must contain exactly four options."
            )

        if not all(
            isinstance(option, str) and option.strip()
            for option in options
        ):
            raise ValueError("Every option must contain text.")

        normalized_options = [
            option.strip().casefold()
            for option in options
        ]

        if len(set(normalized_options)) != 4:
            raise ValueError("MCQ options must be unique.")

        if not isinstance(correct_answer, str):
            raise ValueError("Invalid correct answer.")

        if correct_answer not in options:
            raise ValueError(
                "Correct answer does not match any option."
            )

        if not isinstance(explanation, str) or not explanation.strip():
            raise ValueError("Question explanation is missing.")

        if question.get("question_type") != "MCQ":
            raise ValueError("Unsupported question type.")

        if question.get("difficulty") != difficulty:
            raise ValueError("Generated difficulty does not match.")

        validated_questions.append({
            "question_text": question_text.strip(),
            "question_type": "MCQ",
            "difficulty": difficulty,
            "options": options,
            "correct_answer": correct_answer,
            "explanation": explanation.strip()
        })

    return validated_questions


def create_skill_assessment(
    candidate,
    skill_name,
    difficulty="BEGINNER",
    question_count=5,
    application=None,
    assigned_by=None
):
    """
    Generate and save an assessment.
    Optional application and assigned_by support recruiter assignment.
    """

    difficulty = difficulty.upper()

    questions = generate_skill_questions(
        skill_name=skill_name,
        difficulty=difficulty,
        question_count=question_count
    )

    duration_minutes = calculate_assessment_duration(
        difficulty,
        len(questions)
    )

    with transaction.atomic():

        assessment = SkillAssessment.objects.create(
            candidate=candidate,
            application=application,
            assigned_by=assigned_by,
            skill_name=skill_name.strip(),
            total_questions=len(questions),
            duration_minutes=duration_minutes,
            status=SkillAssessment.Status.PENDING
        )

        for index, question in enumerate(questions, start=1):

            AssessmentQuestion.objects.create(
                assessment=assessment,
                question_text=question["question_text"],
                question_type=question["question_type"],
                difficulty=question["difficulty"],
                options=question["options"],
                correct_answer=question["correct_answer"],
                explanation=question["explanation"],
                points=10,
                order=index
            )

    return assessment


@transaction.atomic
def start_skill_assessment(assessment):
    """
    Start the assessment timer only once.
    """

    assessment = SkillAssessment.objects.select_for_update().get(
        id=assessment.id
    )

    if assessment.status != SkillAssessment.Status.PENDING:
        if assessment.status == SkillAssessment.Status.IN_PROGRESS:
            return assessment

        raise ValueError("Assessment cannot be started.")

    if not assessment.duration_minutes:
        raise ValueError("Assessment duration is not configured.")

    now = timezone.now()

    assessment.started_at = now
    assessment.expires_at = now + timedelta(
        minutes=assessment.duration_minutes
    )
    assessment.status = SkillAssessment.Status.IN_PROGRESS

    assessment.save(
        update_fields=[
            "started_at",
            "expires_at",
            "status",
            "updated_at"
        ]
    )

    return assessment


def evaluate_assessment_answer(
    assessment,
    question_id,
    answer_text
):
    """
    Evaluate an answer internally.
    """

    try:
        question = AssessmentQuestion.objects.get(
            id=question_id,
            assessment=assessment
        )
    except AssessmentQuestion.DoesNotExist:
        raise ValueError("Question not found in this assessment.")

    is_correct = (
        answer_text.strip().casefold()
        == question.correct_answer.strip().casefold()
    )

    marks = question.points if is_correct else 0

    return {
        "question_id": question.id,
        "is_correct": is_correct,
        "marks_obtained": marks,
        "feedback": (
            "Correct answer."
            if is_correct
            else "Incorrect answer. Review this topic."
        )
    }


@transaction.atomic
def complete_skill_assessment(assessment):
    """
    Calculate the final score.
    Unanswered questions receive zero marks.
    """

    assessment = SkillAssessment.objects.select_for_update().get(
        id=assessment.id
    )

    if assessment.status == SkillAssessment.Status.COMPLETED:
        return assessment

    total_questions = assessment.questions.count()

    if total_questions == 0:
        raise ValueError("Assessment has no questions.")

    questions = list(assessment.questions.all())

    answers = AssessmentAnswer.objects.filter(
        assessment=assessment
    )

    total_marks = sum(
        question.points for question in questions
    )

    marks_obtained = sum(
        answer.marks_obtained for answer in answers
    )

    correct_answers = answers.filter(
        is_correct=True
    ).count()

    if total_marks <= 0:
        raise ValueError("Assessment has invalid total marks.")

    percentage = (
        Decimal(marks_obtained) * Decimal("100")
        / Decimal(total_marks)
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    if percentage < 40:
        proficiency = "BEGINNER"
    elif percentage < 70:
        proficiency = "INTERMEDIATE"
    else:
        proficiency = "ADVANCED"

    assessment.total_questions = total_questions
    assessment.correct_answers = correct_answers
    assessment.score = percentage
    assessment.proficiency_level = proficiency
    assessment.status = SkillAssessment.Status.COMPLETED
    assessment.completed_at = timezone.now()

    assessment.save(
        update_fields=[
            "total_questions",
            "correct_answers",
            "score",
            "proficiency_level",
            "status",
            "completed_at",
            "updated_at"
        ]
    )

    return assessment
