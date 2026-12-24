
from django.test import TestCase # type: ignore
from django.core.files.uploadedfile import SimpleUploadedFile # type: ignore
from rest_framework.test import APIClient # type: ignore

from apps.accounts.models import User
from apps.jobs.models import Job
from apps.resumes.models import Resume
from apps.applications.models import JobApplication
from apps.notifications.models import Notification
from apps.audit.models import AuditLog


class ApplicationAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

        
        self.candidate = User.objects.create_user(
            username="test_candidate",
            email="candidate@test.com",
            password="TestPassword123!",
            role=User.Role.CANDIDATE
        )

      
        self.recruiter = User.objects.create_user(
            username="test_recruiter",
            email="recruiter@test.com",
            password="TestPassword123!",
            role=User.Role.RECRUITER
        )

       
        self.other_candidate = User.objects.create_user(
            username="other_candidate",
            email="other@test.com",
            password="TestPassword123!",
            role=User.Role.CANDIDATE
        )

        
        self.job = Job.objects.create(
            recruiter=self.recruiter,
            title="Python Backend Developer Intern",
            company_name="TechNova Solutions",
            description="Python backend development.",
            requirements="Python and Django knowledge.",
            status=Job.Status.PUBLISHED,
            required_skills=["Python", "Django"]
        )

       
        resume_file = SimpleUploadedFile(
            "test_resume.pdf",
            b"Test resume content",
            content_type="application/pdf"
        )

        self.resume = Resume.objects.create(
            candidate=self.candidate,
            file=resume_file,
            original_filename="test_resume.pdf",
            file_type="application/pdf",
            file_size=19,
            status=Resume.Status.PROCESSED
        )

        self.application_url = "/api/applications/"
        self.my_applications_url = "/api/applications/my-applications/"
        self.recruiter_applications_url = "/api/applications/recruiter/"

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def test_candidate_can_submit_application(self):
        self.authenticate(self.candidate)

        response = self.client.post(
            self.application_url,
            {
                "job": self.job.id,
                "resume": self.resume.id,
                "cover_letter": "I am interested in this position."
            },
            format="json"
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(JobApplication.objects.count(), 1)
        self.assertEqual(
            response.data["application"]["status"],
            JobApplication.Status.APPLIED
        )

        self.assertTrue(
            Notification.objects.filter(
                recipient=self.recruiter,
                notification_type=Notification.NotificationType.NEW_APPLICATION
            ).exists()
        )

        self.assertTrue(
            AuditLog.objects.filter(
                model_name="JobApplication",
                action=AuditLog.ActionType.CREATE
            ).exists()
        )

    def test_duplicate_application_is_rejected(self):
        JobApplication.objects.create(
            candidate=self.candidate,
            job=self.job,
            resume=self.resume
        )

        self.authenticate(self.candidate)

        response = self.client.post(
            self.application_url,
            {
                "job": self.job.id,
                "resume": self.resume.id
            },
            format="json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(JobApplication.objects.count(), 1)

    def test_candidate_can_view_own_applications(self):
        JobApplication.objects.create(
            candidate=self.candidate,
            job=self.job,
            resume=self.resume
        )

        self.authenticate(self.candidate)

        response = self.client.get(self.my_applications_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_candidate_cannot_view_other_candidates_applications(self):
        JobApplication.objects.create(
            candidate=self.candidate,
            job=self.job,
            resume=self.resume
        )

        self.authenticate(self.other_candidate)

        response = self.client.get(self.my_applications_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)

    def test_recruiter_can_view_applications_for_own_jobs(self):
        JobApplication.objects.create(
            candidate=self.candidate,
            job=self.job,
            resume=self.resume
        )

        self.authenticate(self.recruiter)

        response = self.client.get(self.recruiter_applications_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_recruiter_can_update_application_status(self):
        application = JobApplication.objects.create(
            candidate=self.candidate,
            job=self.job,
            resume=self.resume
        )

        self.authenticate(self.recruiter)

        response = self.client.patch(
            f"/api/applications/recruiter/{application.id}/status/",
            {"status": "SHORTLISTED"},
            format="json"
        )

        self.assertEqual(response.status_code, 200)

        application.refresh_from_db()

        self.assertEqual(
            application.status,
            JobApplication.Status.SHORTLISTED
        )

        self.assertTrue(
            Notification.objects.filter(
                recipient=self.candidate,
                notification_type=Notification.NotificationType.APPLICATION_UPDATE
            ).exists()
        )

        self.assertTrue(
            AuditLog.objects.filter(
                model_name="JobApplication",
                action=AuditLog.ActionType.UPDATE
            ).exists()
        )

    def test_candidate_can_withdraw_application(self):
        application = JobApplication.objects.create(
            candidate=self.candidate,
            job=self.job,
            resume=self.resume,
            status=JobApplication.Status.SHORTLISTED
        )

        self.authenticate(self.candidate)

        response = self.client.patch(
            f"/api/applications/{application.id}/withdraw/"
        )

        self.assertEqual(response.status_code, 200)

        application.refresh_from_db()

        self.assertEqual(
            application.status,
            JobApplication.Status.WITHDRAWN
        )

        self.assertTrue(
            AuditLog.objects.filter(
                model_name="JobApplication",
                description="Candidate withdrew a job application."
            ).exists()
        )

    def test_non_candidate_cannot_submit_application(self):
        self.authenticate(self.recruiter)

        response = self.client.post(
            self.application_url,
            {
                "job": self.job.id,
                "resume": self.resume.id
            },
            format="json"
        )

        self.assertEqual(response.status_code, 403)
