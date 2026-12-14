from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Application, Company, JobPosting

User = get_user_model()


class JobBoardBase(APITestCase):
    def setUp(self):
        self.employer = User.objects.create_user(
            username="employer", email="employer@example.com", password="test-pass-123"
        )
        self.other_employer = User.objects.create_user(
            username="other", email="other@example.com", password="test-pass-123"
        )
        self.candidate = User.objects.create_user(
            username="candidate", email="candidate@example.com", password="test-pass-123"
        )
        self.company = Company.objects.create(
            owner=self.employer, name="TechNova", location="Lahore",
            description="Software house",
        )
        self.job = JobPosting.objects.create(
            company=self.company, posted_by=self.employer,
            title="Python Developer", description="Build APIs with Django and FastAPI",
            location="Lahore", employment_type="full_time", experience_level="entry",
            salary_min=80000, salary_max=150000,
        )
        self.remote_job = JobPosting.objects.create(
            company=self.company, posted_by=self.employer,
            title="Machine Learning Intern", description="Train ML models",
            location="Remote", employment_type="internship", experience_level="entry",
        )
        self.inactive_job = JobPosting.objects.create(
            company=self.company, posted_by=self.employer,
            title="Old Posting", description="Closed role", location="Karachi",
            is_active=False,
        )


class AuthTests(APITestCase):
    def test_register_returns_user_and_token(self):
        response = self.client.post(
            "/api/auth/register/",
            {"username": "saad", "email": "saad@example.com", "password": "strong-pass-123"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["user"]["username"], "saad")
        self.assertTrue(response.data["token"])

    def test_register_rejects_short_password(self):
        response = self.client.post(
            "/api/auth/register/",
            {"username": "saad", "email": "saad@example.com", "password": "short"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_returns_token(self):
        User.objects.create_user(username="saad", password="strong-pass-123")
        response = self.client.post(
            "/api/auth/login/",
            {"username": "saad", "password": "strong-pass-123"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("token", response.data)

    def test_login_rejects_wrong_password(self):
        User.objects.create_user(username="saad", password="strong-pass-123")
        response = self.client.post(
            "/api/auth/login/",
            {"username": "saad", "password": "wrong-pass"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_me_requires_authentication(self):
        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_returns_current_user(self):
        user = User.objects.create_user(username="saad", password="strong-pass-123")
        self.client.force_authenticate(user=user)
        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "saad")


class CompanyTests(JobBoardBase):
    def test_anyone_can_list_companies(self):
        response = self.client.get("/api/companies/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    def test_anonymous_cannot_create_company(self):
        response = self.client.post("/api/companies/", {"name": "NewCo"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_user_creates_company_as_owner(self):
        self.client.force_authenticate(user=self.candidate)
        response = self.client.post(
            "/api/companies/", {"name": "NewCo", "location": "Lahore"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["owner"], "candidate")

    def test_only_owner_can_edit_company(self):
        self.client.force_authenticate(user=self.other_employer)
        response = self.client.patch(
            f"/api/companies/{self.company.id}/", {"name": "Hijacked"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_edit_company(self):
        self.client.force_authenticate(user=self.employer)
        response = self.client.patch(
            f"/api/companies/{self.company.id}/", {"location": "Islamabad"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["location"], "Islamabad")


class JobPostingTests(JobBoardBase):
    def test_public_list_shows_only_active_jobs(self):
        response = self.client.get("/api/jobs/")
        titles = [job["title"] for job in response.data["results"]]
        self.assertIn("Python Developer", titles)
        self.assertNotIn("Old Posting", titles)

    def test_owner_sees_own_inactive_jobs(self):
        self.client.force_authenticate(user=self.employer)
        response = self.client.get("/api/jobs/")
        titles = [job["title"] for job in response.data["results"]]
        self.assertIn("Old Posting", titles)

    def test_filter_by_location_and_type(self):
        response = self.client.get("/api/jobs/", {"location": "Remote"})
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["title"], "Machine Learning Intern")

        response = self.client.get("/api/jobs/", {"employment_type": "internship"})
        self.assertEqual(response.data["count"], 1)

    def test_search_jobs(self):
        response = self.client.get("/api/jobs/", {"search": "FastAPI"})
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["title"], "Python Developer")

    def test_pagination_shape(self):
        response = self.client.get("/api/jobs/")
        self.assertIn("count", response.data)
        self.assertIn("next", response.data)
        self.assertIn("results", response.data)

    def test_create_job_for_own_company(self):
        self.client.force_authenticate(user=self.employer)
        response = self.client.post(
            "/api/jobs/",
            {
                "company": self.company.id, "title": "Django Developer",
                "description": "DRF APIs", "location": "Lahore",
                "salary_min": 100000, "salary_max": 180000,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["posted_by"], "employer")
        self.assertEqual(response.data["company_name"], "TechNova")

    def test_cannot_post_job_for_someone_elses_company(self):
        self.client.force_authenticate(user=self.other_employer)
        response = self.client.post(
            "/api/jobs/",
            {
                "company": self.company.id, "title": "Fake Job",
                "description": "Not mine", "location": "Lahore",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_salary_range_validation(self):
        self.client.force_authenticate(user=self.employer)
        response = self.client.post(
            "/api/jobs/",
            {
                "company": self.company.id, "title": "Bad Salary",
                "description": "x", "location": "Lahore",
                "salary_min": 200000, "salary_max": 100000,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_only_owner_can_edit_or_delete_job(self):
        self.client.force_authenticate(user=self.other_employer)
        patch = self.client.patch(
            f"/api/jobs/{self.job.id}/", {"title": "Hijacked"}, format="json"
        )
        self.assertEqual(patch.status_code, status.HTTP_403_FORBIDDEN)
        delete = self.client.delete(f"/api/jobs/{self.job.id}/")
        self.assertEqual(delete.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_deactivate_job(self):
        self.client.force_authenticate(user=self.employer)
        response = self.client.patch(
            f"/api/jobs/{self.job.id}/", {"is_active": False}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["is_active"])


class ApplicationTests(JobBoardBase):
    def test_candidate_can_apply(self):
        self.client.force_authenticate(user=self.candidate)
        response = self.client.post(
            f"/api/jobs/{self.job.id}/apply/",
            {"cover_letter": "I love Python."},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], "pending")
        self.assertEqual(response.data["applicant"], "candidate")

    def test_anonymous_cannot_apply(self):
        response = self.client.post(f"/api/jobs/{self.job.id}/apply/", {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_cannot_apply_twice(self):
        Application.objects.create(job=self.job, applicant=self.candidate)
        self.client.force_authenticate(user=self.candidate)
        response = self.client.post(f"/api/jobs/{self.job.id}/apply/", {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_apply_to_own_job(self):
        self.client.force_authenticate(user=self.employer)
        response = self.client.post(f"/api/jobs/{self.job.id}/apply/", {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_applicant_sees_only_own_applications(self):
        Application.objects.create(job=self.job, applicant=self.candidate)
        stranger = User.objects.create_user(username="stranger", password="test-pass-123")
        self.client.force_authenticate(user=stranger)
        response = self.client.get("/api/applications/")
        self.assertEqual(response.data["count"], 0)

        self.client.force_authenticate(user=self.candidate)
        response = self.client.get("/api/applications/")
        self.assertEqual(response.data["count"], 1)

    def test_employer_sees_applications_to_own_jobs(self):
        Application.objects.create(job=self.job, applicant=self.candidate)
        self.client.force_authenticate(user=self.employer)
        response = self.client.get("/api/applications/")
        self.assertEqual(response.data["count"], 1)

    def test_owner_can_update_application_status(self):
        application = Application.objects.create(job=self.job, applicant=self.candidate)
        self.client.force_authenticate(user=self.employer)
        response = self.client.patch(
            f"/api/applications/{application.id}/status/",
            {"status": "shortlisted"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "shortlisted")

    def test_applicant_cannot_update_own_status(self):
        application = Application.objects.create(job=self.job, applicant=self.candidate)
        self.client.force_authenticate(user=self.candidate)
        response = self.client.patch(
            f"/api/applications/{application.id}/status/",
            {"status": "hired"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_filter_applications_by_status(self):
        Application.objects.create(
            job=self.job, applicant=self.candidate, status="shortlisted"
        )
        self.client.force_authenticate(user=self.candidate)
        response = self.client.get("/api/applications/", {"status": "pending"})
        self.assertEqual(response.data["count"], 0)
        response = self.client.get("/api/applications/", {"status": "shortlisted"})
        self.assertEqual(response.data["count"], 1)
