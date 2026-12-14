# Job Board API (Django + Django REST Framework)

A REST API for a job board: employers create company profiles and job
postings, candidates search and apply, and employers review applications and
update their status. Built with Django, Django REST Framework, token
authentication, object-level permissions, filtering/search/pagination, and a
full automated test suite.

## Features

- **Authentication:** registration and login returning DRF auth tokens
  (session auth also enabled for the browsable API/admin).
- **Companies:** CRUD with owner-only editing; anyone can browse.
- **Job postings:** CRUD with owner-only editing, salary-range validation,
  employment type / experience level choices, active/inactive visibility
  (the public board shows active postings; owners also see their own
  inactive ones). You can only post jobs for a company you own.
- **Applications:** candidates apply with an optional cover letter; duplicate
  applications and applying to your own posting are rejected (also enforced
  by a database unique constraint). Applicants see only their own
  applications; job owners see applications to their postings and can move
  them through `pending → reviewed → shortlisted → rejected/hired`.
- **Discovery:** filtering (`location`, `employment_type`,
  `experience_level`, `company`, `is_active`, application `status`),
  full-text-style search over title/description/company, ordering, and
  page-number pagination (10 per page).
- **Admin:** companies, postings, and applications registered in Django admin.
- **Tests:** 30 Django/DRF tests covering auth, permissions, filtering,
  search, pagination shape, validation, and the application workflow.

## Tech stack

Python 3.12 · Django · Django REST Framework · django-filter · SQLite

## Setup

```bash
git clone https://github.com/muhammadsaadafzal1-code/django-rest-job-board-api.git
cd django-rest-job-board-api
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

The browsable API is at <http://127.0.0.1:8000/api/> and the admin at
<http://127.0.0.1:8000/admin/> (create a superuser with
`python manage.py createsuperuser`).

Configuration is via environment variables — see `.env.example`
(`DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`). Local
development works with the built-in defaults; set a real secret key and
`DJANGO_DEBUG=0` before deploying.

## API endpoints

| Method | Endpoint                              | Auth       | Description                                   |
|--------|---------------------------------------|------------|-----------------------------------------------|
| POST   | `/api/auth/register/`                 | Public     | Register; returns user + token                |
| POST   | `/api/auth/login/`                    | Public     | Login; returns auth token                     |
| GET    | `/api/auth/me/`                       | Token      | Current user's profile                        |
| GET    | `/api/companies/`                     | Public     | List/search companies (paginated)             |
| POST   | `/api/companies/`                     | Token      | Create a company (you become the owner)       |
| GET/PATCH/DELETE | `/api/companies/{id}/`      | Public / owner | View, or owner-only edit/delete           |
| GET    | `/api/jobs/`                          | Public     | List active jobs; filter/search/order/page    |
| POST   | `/api/jobs/`                          | Token      | Create a posting for your own company         |
| GET/PATCH/DELETE | `/api/jobs/{id}/`           | Public / owner | View, or owner-only edit/delete           |
| POST   | `/api/jobs/{id}/apply/`               | Token      | Apply to a posting (optional cover letter)    |
| GET    | `/api/applications/`                  | Token      | Your applications + applications to your jobs |
| GET    | `/api/applications/{id}/`             | Token      | One application (applicant or job owner)      |
| PATCH  | `/api/applications/{id}/status/`      | Job owner  | Update application status                     |

Send the token as `Authorization: Token <your-token>`.

### Example flow

```bash
# Register as an employer
curl -X POST http://127.0.0.1:8000/api/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{"username": "employer", "email": "hr@example.com", "password": "strong-pass-123"}'
# -> {"user": {...}, "token": "abc123..."}

TOKEN=abc123...

# Create a company
curl -X POST http://127.0.0.1:8000/api/companies/ \
  -H "Authorization: Token $TOKEN" -H "Content-Type: application/json" \
  -d '{"name": "TechNova", "location": "Lahore", "description": "Software house"}'

# Post a job (company = the id returned above)
curl -X POST http://127.0.0.1:8000/api/jobs/ \
  -H "Authorization: Token $TOKEN" -H "Content-Type: application/json" \
  -d '{"company": 1, "title": "Python Developer",
       "description": "Build APIs with Django and FastAPI",
       "location": "Lahore", "employment_type": "full_time",
       "experience_level": "entry", "salary_min": 80000, "salary_max": 150000}'

# Search jobs (public)
curl "http://127.0.0.1:8000/api/jobs/?search=Python&location=Lahore"

# Apply as a candidate (with the candidate's token)
curl -X POST http://127.0.0.1:8000/api/jobs/1/apply/ \
  -H "Authorization: Token $CANDIDATE_TOKEN" -H "Content-Type: application/json" \
  -d '{"cover_letter": "I build Django and FastAPI backends."}'
```

## Testing

```bash
python manage.py test
```

## Project structure

```
django-rest-job-board-api/
├── config/
│   ├── settings.py     # Env-driven settings, DRF config
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── jobs/
│   ├── models.py       # Company, JobPosting, Application
│   ├── serializers.py
│   ├── views.py        # Auth views + viewsets + apply/status actions
│   ├── permissions.py  # IsOwnerOrReadOnly
│   ├── urls.py         # Router + auth routes
│   ├── admin.py
│   ├── tests.py        # 30 tests
│   └── migrations/
├── manage.py
├── requirements.txt
└── .env.example
```

## Limitations

- **SQLite** is used for zero-setup local development; a production
  deployment should switch to PostgreSQL (a settings change) and serve via
  Gunicorn/Uvicorn behind a reverse proxy with `DEBUG` off.
- **Token auth** is DRF's built-in token (no expiry/refresh). A public
  product would typically use JWT with refresh rotation or OAuth.
- **No file uploads** (CVs), email notifications, or password-reset flow.
- **No rate limiting or spam protection** on registration/applications.
- Salaries are plain monthly PKR integers; no currency conversion.

## Author

Muhammad Saad Afzal — [GitHub](https://github.com/muhammadsaadafzal1-code)
