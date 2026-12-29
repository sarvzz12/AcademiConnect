# AcademiaPulse

**Academic Communication & Task Management Platform**

A Django-based web application for colleges and universities connecting Teachers and Students for announcements, academic tasks, assignments, assignment submissions, study materials, and moderated class group discussions.

## Features

- **Role-Based Dashboards**: Separate tailored dashboards for Teachers and Students.
- **Streamlined Django Admin (`/admin/`)**:
  - `ACCOUNTS` → `Students` (single combined form creates `User` + `StudentProfile`)
  - `ACCOUNTS` → `Teachers` (single combined form creates `User` + `TeacherProfile`)
  - `AUTHENTICATION AND AUTHORIZATION` → `Groups`
  - Direct `Users` admin is hidden from the index to keep account creation simple while preserving the underlying `accounts.User` model.
- **Announcements, Tasks, Assignments & Submissions**: Full creation, filtering, student completion tracking, file submission, and grading with feedback.
- **Study Materials Repository**: Upload, search, filter by subject/file type, and download resources.
- **Class Discussions (Moderated Group Chat)**: Shared class discussion room where all members can read messages and teachers toggle `Can Chat` vs `View Only` permissions per student (enforced on the backend).
- **Notifications**: In-app unread counters and notification feed.
- **Security**: Hashed passwords (`create_user` / `set_password`), CSRF protection, role-based access control, backend file type/size validation, HTML escaping in chat rendering.

## Tech Stack

- **Backend**: Django 6.0 (Python 3.12)
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Database**: SQLite (local default), MySQL (`USE_MYSQL=True`), or PostgreSQL (`DATABASE_URL`)
- **Production Serving**: Gunicorn + WhiteNoise (configured in `Procfile`, `build.sh`, and `render.yaml`)

## Local Setup

```bash
python -m venv venv
# Windows PowerShell:
venv\Scripts\Activate.ps1
# Linux/macOS:
# source venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python seed_data.py
python manage.py createsuperuser
python manage.py runserver
```

Visit:
- Portal: `http://127.0.0.1:8000/`
- Admin: `http://127.0.0.1:8000/admin/`

### Demo Credentials (Development Only)

- **Teacher**: `teacher@example.com` / `Teacher@123`
- **Student (Can Chat)**: `student@example.com` / `Student@123`
- **Student (Can Chat)**: `arun@example.com` / `Student@123`
- **Student (View Only)**: `priya@example.com` / `Student@123`
- **Student (View Only)**: `rahul@example.com` / `Student@123`

## Deployment (Vercel / Render / Railway / VPS)

Copy `.env.example` values to your hosting platform environment variables:

- `SECRET_KEY` — strong random string
- `DEBUG` — `False`
- `ALLOWED_HOSTS` — comma-separated hostnames (`.vercel.app` is auto-added on Vercel)
- `CSRF_TRUSTED_ORIGINS` — comma-separated HTTPS origins (`https://*.vercel.app` is auto-added on Vercel)
- `DATABASE_URL` — PostgreSQL/MySQL connection string (e.g., Supabase Postgres) or `USE_MYSQL=True` with `DB_*` variables
- `SEED_DEMO_DATA` — `true` only if you want initial demo records seeded on build

**Vercel setup**: Push this repo to GitHub and import it on Vercel. `vercel.json` configures the native Django runtime, `academiapulse/wsgi.py` (`application` + `app` alias), and `collectstatic`.

**One-click Render setup**: Push this repo to GitHub and deploy using `render.yaml` (runs `build.sh` and starts Gunicorn).

> Note: On ephemeral cloud filesystems, configure persistent object storage (e.g. S3/Cloudflare R2) for user-uploaded `media/` files.

## Testing

```bash
python manage.py check
python manage.py test
```
