from django.db.models import Q
from rest_framework import generics, permissions, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Application, Company, JobPosting
from .permissions import IsOwnerOrReadOnly
from .serializers import (
    ApplicationSerializer,
    ApplicationStatusSerializer,
    CompanySerializer,
    JobPostingSerializer,
    RegisterSerializer,
    UserSerializer,
)


class RegisterView(generics.CreateAPIView):
    """POST /api/auth/register/ — create an account, returns user + token."""

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {"user": UserSerializer(user).data, "token": token.key},
            status=status.HTTP_201_CREATED,
        )


class LoginView(ObtainAuthToken):
    """POST /api/auth/login/ — username + password, returns an auth token."""


class MeView(generics.RetrieveAPIView):
    """GET /api/auth/me/ — the authenticated user's profile."""

    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class CompanyViewSet(viewsets.ModelViewSet):
    queryset = Company.objects.select_related("owner").prefetch_related("job_postings")
    serializer_class = CompanySerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]
    filterset_fields = ["location"]
    search_fields = ["name", "description", "location"]
    ordering_fields = ["name", "created_at"]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class JobPostingViewSet(viewsets.ModelViewSet):
    serializer_class = JobPostingSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]
    filterset_fields = [
        "company", "location", "employment_type", "experience_level", "is_active",
    ]
    search_fields = ["title", "description", "location", "company__name"]
    ordering_fields = ["created_at", "salary_min", "salary_max"]

    def get_queryset(self):
        queryset = (
            JobPosting.objects.select_related("company", "posted_by")
            .prefetch_related("applications")
        )
        # The public board shows active postings; owners also see their own
        # inactive ones so they can reactivate or edit them.
        user = self.request.user
        if user.is_authenticated:
            return queryset.filter(Q(is_active=True) | Q(posted_by=user))
        return queryset.filter(is_active=True)

    def perform_create(self, serializer):
        serializer.save(posted_by=self.request.user)

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAuthenticated])
    def apply(self, request, pk=None):
        """POST /api/jobs/{id}/apply/ — apply to this posting."""
        job = self.get_object()
        if job.posted_by == request.user:
            return Response(
                {"detail": "You cannot apply to your own job posting."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if Application.objects.filter(job=job, applicant=request.user).exists():
            return Response(
                {"detail": "You have already applied to this job."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = ApplicationSerializer(
            data={"job": job.id, "cover_letter": request.data.get("cover_letter", "")},
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save(applicant=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ApplicationViewSet(viewsets.ReadOnlyModelViewSet):
    """Applicants see their own applications; job owners see applications to
    their postings and can update their status."""

    serializer_class = ApplicationSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status", "job"]
    ordering_fields = ["created_at"]

    def get_queryset(self):
        user = self.request.user
        return (
            Application.objects.select_related("job", "job__company", "applicant")
            .filter(Q(applicant=user) | Q(job__posted_by=user))
            .distinct()
        )

    @action(detail=True, methods=["patch"])
    def status(self, request, pk=None):
        """PATCH /api/applications/{id}/status/ — owner-only status update."""
        application = self.get_object()
        if application.job.posted_by != request.user:
            return Response(
                {"detail": "Only the job owner can update application status."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = ApplicationStatusSerializer(application, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(ApplicationSerializer(application).data)
