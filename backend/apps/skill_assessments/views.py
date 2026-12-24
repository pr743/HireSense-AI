
from django.db import transaction # type: ignore
from django.utils import timezone # type: ignore

from rest_framework import serializers, status # type: ignore
from rest_framework.views import APIView # type: ignore
from rest_framework.response import Response # type: ignore
from rest_framework.permissions import IsAuthenticated # type: ignore

from drf_spectacular.utils import extend_schema, inline_serializer # type: ignore

from apps.applications.models import JobApplication

from apps.skill_assessments.models import (
    SkillAssessment,
    AssessmentAnswer,
    AssessmentQuestion,
)

from apps.skill_assessments.serializers import (
    CreateSkillAssessmentSerializer,
    SkillAssessmentSerializer,
    SubmitAssessmentAnswerSerializer,
    AssessmentResultSerializer,
)

from apps.skill_assessments.services import (
    create_skill_assessment,
    start_skill_assessment,
    evaluate_assessment_answer,
    complete_skill_assessment,
)


class CreateSkillAssessmentView(APIView):

    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=CreateSkillAssessmentSerializer,
        responses={
            201: SkillAssessmentSerializer,
            400: None,
            403: None,
            404: None,
            503: None,
        },
    )
    def post(self, request):

        if request.user.role != "RECRUITER":
            return Response(
                {"error": "Only recruiters can assign assessments."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = CreateSkillAssessmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        application_id = serializer.validated_data["application_id"]

        try:
            application = JobApplication.objects.select_related(
                "job", "candidate"
            ).get(
                id=application_id,
                job__recruiter=request.user,
            )
        except JobApplication.DoesNotExist:
            return Response(
                {"error": "Application not found or access denied."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            assessment_data = {
                key: value
                for key, value in serializer.validated_data.items()
                if key in ["skill_name", "difficulty", "question_count"]
            }

            assessment = create_skill_assessment(
                candidate=application.candidate,
                application=application,
                assigned_by=request.user,
                **assessment_data,
            )

        except Exception:
            return Response(
                {"error": "Unable to generate assessment. Please try again."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response(
            SkillAssessmentSerializer(assessment).data,
            status=status.HTTP_201_CREATED,
        )


class MySkillAssessmentsView(APIView):

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: None, 403: None})
    def get(self, request):

        if request.user.role != "CANDIDATE":
            return Response(
                {"error": "Only candidates can view assigned assessments."},
                status=status.HTTP_403_FORBIDDEN,
            )

        assessments = SkillAssessment.objects.filter(
            candidate=request.user
        ).order_by("-created_at")

        data = []

        for assessment in assessments:
            data.append({
                "id": assessment.id,
                "application_id": assessment.application_id,
                "skill_name": assessment.skill_name,
                "total_questions": assessment.total_questions,
                "duration_minutes": assessment.duration_minutes,
                "status": assessment.status,
                "created_at": assessment.created_at,
                "started_at": assessment.started_at,
                "expires_at": assessment.expires_at,
            })

        return Response(data, status=status.HTTP_200_OK)


class StartSkillAssessmentView(APIView):

    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=None,
        responses={
            200: None,
            400: None,
            403: None,
            404: None,
        },
    )
    def post(self, request, assessment_id):

        if request.user.role != "CANDIDATE":
            return Response(
                {"error": "Only candidates can start assessments."},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            with transaction.atomic():

                assessment = SkillAssessment.objects.select_for_update().get(
                    id=assessment_id,
                    candidate=request.user,
                )

                if assessment.status == SkillAssessment.Status.COMPLETED:
                    return Response(
                        {"error": "This assessment is already completed."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if assessment.status == SkillAssessment.Status.FAILED:
                    return Response(
                        {"error": "This assessment is no longer available."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

               
                if assessment.status == SkillAssessment.Status.PENDING:
                    assessment = start_skill_assessment(assessment)

                if (
                    assessment.expires_at is None
                    or timezone.now() >= assessment.expires_at
                ):
                    assessment = complete_skill_assessment(assessment)

                    return Response(
                        {
                            "error": "Time limit exceeded. Assessment is closed.",
                            "assessment_status": assessment.status,
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                answered_ids = set(
                    AssessmentAnswer.objects.filter(
                        assessment=assessment
                    ).values_list("question_id", flat=True)
                )

                question_data = []

                for question in assessment.questions.order_by("order"):
                    question_data.append({
                        "id": question.id,
                        "question_text": question.question_text,
                        "question_type": question.question_type,
                        "difficulty": question.difficulty,
                        "options": question.options,
                        "points": question.points,
                        "order": question.order,
                        "is_answered": question.id in answered_ids,
                    })

                return Response(
                    {
                        "id": assessment.id,
                        "skill_name": assessment.skill_name,
                        "total_questions": assessment.total_questions,
                        "duration_minutes": assessment.duration_minutes,
                        "started_at": assessment.started_at,
                        "expires_at": assessment.expires_at,
                        "status": assessment.status,
                        "questions": question_data,
                    },
                    status=status.HTTP_200_OK,
                )

        except SkillAssessment.DoesNotExist:
            return Response(
                {"error": "Assessment not found."},
                status=status.HTTP_404_NOT_FOUND,
            )


class SubmitAssessmentAnswerView(APIView):

    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=SubmitAssessmentAnswerSerializer,
        responses={
            200: None,
            400: None,
            403: None,
            404: None,
        },
    )
    def post(self, request, assessment_id):

        if request.user.role != "CANDIDATE":
            return Response(
                {"error": "Only candidates can submit answers."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = SubmitAssessmentAnswerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        question_id = serializer.validated_data["question_id"]
        answer_text = serializer.validated_data["answer_text"]

        try:
            with transaction.atomic():

                assessment = SkillAssessment.objects.select_for_update().get(
                    id=assessment_id,
                    candidate=request.user,
                )

                if assessment.status != SkillAssessment.Status.IN_PROGRESS:
                    return Response(
                        {"error": "Start the assessment before submitting answers."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if (
                    assessment.expires_at is None
                    or timezone.now() >= assessment.expires_at
                ):
                    assessment = complete_skill_assessment(assessment)

                    return Response(
                        {
                            "error": "Time limit exceeded. Assessment has been closed.",
                            "assessment_status": assessment.status,
                            "total_questions": assessment.total_questions,
                            "correct_answers": assessment.correct_answers,
                            "score": str(assessment.score),
                            "proficiency_level": assessment.proficiency_level,
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                question = AssessmentQuestion.objects.get(
                    id=question_id,
                    assessment=assessment,
                )

                if AssessmentAnswer.objects.filter(
                    assessment=assessment,
                    question=question,
                ).exists():
                    return Response(
                        {"error": "You have already answered this question."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                result = evaluate_assessment_answer(
                    assessment=assessment,
                    question_id=question_id,
                    answer_text=answer_text,
                )

                AssessmentAnswer.objects.create(
                    assessment=assessment,
                    question=question,
                    answer_text=answer_text,
                    is_correct=result["is_correct"],
                    marks_obtained=result["marks_obtained"],
                    feedback=result["feedback"],
                )

                answered_count = AssessmentAnswer.objects.filter(
                    assessment=assessment
                ).count()

                total_questions = assessment.questions.count()

                if answered_count == total_questions:
                    assessment = complete_skill_assessment(assessment)

                    return Response(
                        {
                            "message": "Assessment completed successfully.",
                            "assessment_status": assessment.status,
                            "total_questions": assessment.total_questions,
                            "correct_answers": assessment.correct_answers,
                            "score": str(assessment.score),
                            "proficiency_level": assessment.proficiency_level,
                        },
                        status=status.HTTP_200_OK,
                    )

                return Response(
                    {
                        "message": "Answer submitted successfully.",
                        "answered_questions": answered_count,
                        "remaining_questions": total_questions - answered_count,
                        "assessment_status": assessment.status,
                        "expires_at": assessment.expires_at,
                    },
                    status=status.HTTP_200_OK,
                )

        except SkillAssessment.DoesNotExist:
            return Response(
                {"error": "Assessment not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        except AssessmentQuestion.DoesNotExist:
            return Response(
                {"error": "Question not found in this assessment."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except ValueError as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class AssessmentResultView(APIView):

    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={
            200: AssessmentResultSerializer,
            400: None,
            403: None,
            404: None,
        },
    )
    def get(self, request, assessment_id):

        if request.user.role != "CANDIDATE":
            return Response(
                {"error": "Only candidates can view assessment results."},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            with transaction.atomic():

                assessment = SkillAssessment.objects.select_for_update().get(
                    id=assessment_id,
                    candidate=request.user,
                )

                if (
                    assessment.status == SkillAssessment.Status.IN_PROGRESS
                    and (
                        assessment.expires_at is None
                        or timezone.now() >= assessment.expires_at
                    )
                ):
                    assessment = complete_skill_assessment(assessment)

                if assessment.status != SkillAssessment.Status.COMPLETED:
                    return Response(
                        {"error": "Assessment is not completed yet."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

        except SkillAssessment.DoesNotExist:
            return Response(
                {"error": "Assessment not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            AssessmentResultSerializer(assessment).data,
            status=status.HTTP_200_OK,
        )


class RecruiterApplicationAssessmentResultsView(APIView):

    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={
            200: inline_serializer(
                name="RecruiterApplicationAssessmentResult",
                fields={
                    "id": serializers.IntegerField(),
                    "application_id": serializers.IntegerField(),
                    "candidate_id": serializers.IntegerField(),
                    "skill_name": serializers.CharField(),
                    "total_questions": serializers.IntegerField(),
                    "correct_answers": serializers.IntegerField(),
                    "score": serializers.CharField(),
                    "proficiency_level": serializers.CharField(),
                    "duration_minutes": serializers.IntegerField(),
                    "completed_at": serializers.DateTimeField(),
                    "status": serializers.CharField(),
                },
                many=True,
            ),
            403: None,
        },
    )
    def get(self, request, application_id):

        if request.user.role != "RECRUITER":
            return Response(
                {"error": "Only recruiters can view assessment results."},
                status=status.HTTP_403_FORBIDDEN,
            )

        assessments = SkillAssessment.objects.filter(
            application_id=application_id,
            application__job__recruiter=request.user,
            status=SkillAssessment.Status.COMPLETED,
        ).order_by("-completed_at")

        data = []

        for assessment in assessments:
            data.append({
                "id": assessment.id,
                "application_id": assessment.application_id,
                "candidate_id": assessment.candidate_id,
                "skill_name": assessment.skill_name,
                "total_questions": assessment.total_questions,
                "correct_answers": assessment.correct_answers,
                "score": str(assessment.score),
                "proficiency_level": assessment.proficiency_level,
                "duration_minutes": assessment.duration_minutes,
                "completed_at": assessment.completed_at,
                "status": assessment.status,
            })

        return Response(data, status=status.HTTP_200_OK)
