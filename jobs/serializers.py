from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Application, Company, JobPosting

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["id", "username", "email", "password"]

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email"]


class CompanySerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source="owner.username")
    job_count = serializers.SerializerMethodField()

    class Meta:
        model = Company
        fields = [
            "id", "owner", "name", "description", "website", "location",
            "job_count", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_job_count(self, obj):
        return obj.job_postings.count()


class JobPostingSerializer(serializers.ModelSerializer):
    company_name = serializers.ReadOnlyField(source="company.name")
    posted_by = serializers.ReadOnlyField(source="posted_by.username")
    application_count = serializers.SerializerMethodField()

    class Meta:
        model = JobPosting
        fields = [
            "id", "company", "company_name", "posted_by", "title", "description",
            "location", "employment_type", "experience_level", "salary_min",
            "salary_max", "is_active", "application_deadline",
            "application_count", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_application_count(self, obj):
        return obj.applications.count()

    def validate(self, attrs):
        salary_min = attrs.get("salary_min", getattr(self.instance, "salary_min", None))
        salary_max = attrs.get("salary_max", getattr(self.instance, "salary_max", None))
        if salary_min is not None and salary_max is not None and salary_max < salary_min:
            raise serializers.ValidationError(
                {"salary_max": "Must be greater than or equal to salary_min."}
            )
        return attrs

    def validate_company(self, company):
        request = self.context.get("request")
        if request and company.owner != request.user:
            raise serializers.ValidationError(
                "You can only post jobs for a company you own."
            )
        return company


class ApplicationSerializer(serializers.ModelSerializer):
    applicant = serializers.ReadOnlyField(source="applicant.username")
    job_title = serializers.ReadOnlyField(source="job.title")
    company_name = serializers.ReadOnlyField(source="job.company.name")

    class Meta:
        model = Application
        fields = [
            "id", "job", "job_title", "company_name", "applicant",
            "cover_letter", "status", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "status", "created_at", "updated_at"]


class ApplicationStatusSerializer(serializers.ModelSerializer):
    """Used by the job owner to update an application's status."""

    class Meta:
        model = Application
        fields = ["id", "status"]
