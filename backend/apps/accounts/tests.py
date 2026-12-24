from django.test import TestCase
from .models import User


class UserModelTest(TestCase):

    def test_create_candidate_user(self):
        user = User.objects.create_user(
            username="candidate_test",
            email="candidate@example.com",
            password="TestPassword123",
        )

        self.assertEqual(user.role, User.Role.CANDIDATE)
        self.assertEqual(user.username, "candidate_test")
        self.assertTrue(user.check_password("TestPassword123"))

    def test_create_recruiter_user(self):
        user = User.objects.create_user(
            username="recruiter_test",
            email="recruiter@example.com",
            password="TestPassword123",
            role=User.Role.RECRUITER,
        )

        self.assertEqual(user.role, User.Role.RECRUITER)