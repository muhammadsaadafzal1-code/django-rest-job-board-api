from django.contrib import admin

from .models import Application, Company, JobPosting


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ["name", "owner", "location", "created_at"]
    search_fields = ["name", "location"]


@admin.register(JobPosting)
class JobPostingAdmin(admin.ModelAdmin):
    list_display = ["title", "company", "location", "employment_type", "is_active", "created_at"]
    list_filter = ["employment_type", "experience_level", "is_active"]
    search_fields = ["title", "description", "company__name"]


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ["applicant", "job", "status", "created_at"]
    list_filter = ["status"]
