# AcademiConnect (AcademiaPulse)

**Academic Communication & Task Management Platform**

A full-stack Django web application for colleges and universities that connects **Administrators**, **Teachers**, and **Students** in one modern, responsive academic SaaS portal.

- **Live Portal:** https://academiconnect-ten.vercel.app
- **Live Admin Panel:** https://academiconnect-ten.vercel.app/admin/
- **GitHub Repository:** https://github.com/sarvzz12/AcademiConnect
- **Full Technical Documentation:** [DOCUMENTATION.md](./DOCUMENTATION.md)

---

## Table of Contents

- [Overview](#overview)
- [Features by Role](#features-by-role)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Local Setup (Step-by-Step)](#local-setup-step-by-step)
- [Demo Accounts (Development / Seeded)](#demo-accounts-development--seeded)
- [Environment Variables](#environment-variables)
- [Production Deployment (Vercel + Supabase)](#production-deployment-vercel--supabase)
- [Admin Panel Workflow](#admin-panel-workflow)
- [Testing](#testing)
- [Important Production Notes](#important-production-notes)
- [Troubleshooting](#troubleshooting)

---

## Overview

AcademiConnect replaces scattered college WhatsApp groups and paper tracking with one structured platform for:

- **Announcements** with optional attachments
- **Academic Tasks** with priorities (`Low`, `Medium`, `High`), deadlines, and student completion tracking
- **Assignments & Submissions** with file uploads, teacher grading, marks, and feedback
- **Study Materials** repository with search, subject filtering, and file-type filtering
- **Class Discussions (Moderated Group Chat)** — shared class discussion rooms where **everyone in the class can read**, and **teachers control which students can post** (`Can Chat` vs. `View Only`, strictly enforced on the backend)
- **Notifications** — unread badge counters and notification center
- **Streamlined Django Admin** — manage `Students` and `Teachers` via single combined forms instead of creating `User` and `Profile` records separately

---

## Features by Role

### Administrator (`/admin/`)
- Sees a clean, simplified admin homepage:
  - **Accounts** → **Students** (`Add` / `Change`), **Teachers** (`Add` / `Change`)
  - **Authentication and Authorization** → **Groups** (`Add` / `Change`)
  - *(The raw `Users` list is intentionally hidden from the index to avoid confusion, while `accounts.User` still powers authentication behind the scenes.)*
- Create a **Student** in one form (auto-creates `User` + `StudentProfile`, hashes password, sets `is_student=True`)
- Create a **Teacher** in one form (auto-creates `User` + `TeacherProfile`, hashes password, sets `is_teacher=True`)
- Edit accounts, reset passwords safely, view/search/filter records, and bulk **Activate / Deactivate** accounts

### Teacher
- **Dashboard:** Active tasks, active assignments, pending submissions, total students, upcoming deadlines with submission progress bars, recent announcements, and recent submissions
- **Announcements:** Create, search, filter by class, download attachments, delete own posts
- **Tasks:** Create tasks with priority and deadline, track completion counts across students, delete own tasks
- **Assignments & Submissions:** Create assignments with max marks and reference files, filter submissions (`All`, `Submitted`, `Pending`, `Reviewed`), grade submissions with marks & feedback
- **Study Materials:** Upload, search, filter, and delete study resources
- **Class Discussions:** Send messages/attachments to class group rooms and toggle each student between **Can Chat** and **View Only**
- **Students Directory:** Search students by name, username, or student ID and toggle class discussion access
- **Profile & Notifications:** Edit profile info/avatar and manage notifications

### Student
- **Dashboard:** Pending tasks, pending assignments, announcements count, available materials count, upcoming deadlines, recent announcements, and recent study materials
- **Announcements:** View and search class announcements and download attachments
- **Tasks:** Filter by priority/status and toggle tasks between **Pending** / **Completed**
- **Assignments:** View assignment details, download reference files, upload/resubmit assignment files, and view marks & teacher feedback
- **Study Materials:** Browse, search, filter by subject/file type, and download resources
- **Class Discussions:**
  - **Can Chat:** Read all messages, post messages, and attach allowed files (`PDF`, `DOC`, `DOCX`, `JPG`, `PNG`)
  - **View Only:** Read all messages and download attachments, with a clear view-only banner (posting is blocked both in UI and server-side with `403 Forbidden`)
- **Profile & Notifications:** Edit profile details/avatar and view notifications

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Django 6.0 (Python 3.12) |
| **Frontend** | HTML5, CSS3 (custom responsive design system), Vanilla JavaScript (ES6) |
| **Database** | SQLite (local default), PostgreSQL via `DATABASE_URL` (production on Supabase), or MySQL via `USE_MYSQL=True` |
| **Static Files** | WhiteNoise (`CompressedStaticFilesStorage` in production) |
| **Hosting** | Vercel Serverless Python (`bom1` Mumbai region, `academiapulse/wsgi.py`) |
| **Alternative Hosting** | Render (`render.yaml` + `build.sh`), Gunicorn (`Procfile`), or any VPS |

> **No React or heavy frontend framework** is used — all pages are server-rendered Django templates enhanced with lightweight Vanilla JS and AJAX endpoints.

---

## Project Structure

```text
academiapulse/
├── academiapulse/          # Core Django project configuration
│   ├── settings.py         # Env-driven config (DB, security, static, sessions)
│   ├── urls.py             # All page and JSON API routes + /favicon.ico (204)
│   ├── wsgi.py             # WSGI entrypoint (`application` + Vercel `app` alias)
│   └── asgi.py             # ASGI entrypoint
├── accounts/               # Custom User, StudentProfile, TeacherProfile
│   ├── models.py           # Auth & profile models
│   ├── forms.py            # Combined Student & Teacher create/edit forms
│   ├── admin.py            # Clean Students/Teachers admin (hides raw Users)
│   ├── views.py            # Login, logout, profile management
│   └── tests.py            # Automated tests (admin, RBAC, validators)
├── announcements/          # Class announcements CRUD & notifications
├── tasks/                  # Academic tasks & completion tracking
├── assignments/            # Assignments, file submissions & grading
├── materials/              # Study materials repository
├── messaging/              # Moderated group discussions (AcademicGroup, GroupMember, Message)
├── notifications/          # In-app notification center & mark-read APIs
├── portal/                 # Dashboards, Students directory, validators, context processor
├── dashboard/              # Reserved Django app module
├── templates/              # Responsive Django HTML templates
│   ├── base.html           # Sidebar, topbar, toast container
│   ├── accounts/           # Login page
│   ├── admin/accounts/     # Custom combined Student & Teacher admin forms
│   ├── dashboard/          # Teacher & Student dashboards
│   ├── announcements/      # Announcements UI
│   ├── tasks/              # Tasks UI
│   ├── assignments/        # Assignments & Submissions management UI
│   ├── materials/          # Materials repository UI
│   ├── messaging/          # Class Discussions UI (polling + XSS escaping)
│   ├── students/           # Teacher Students Directory UI
│   ├── notifications/      # Notifications Center UI
│   └── profile/            # Profile view/edit UI
├── static/                 # Global CSS design tokens & main.js helpers
├── media/                  # Local uploaded files (gitignored)
├── seed_data.py            # Idempotent demo & admin account seeder
├── requirements.txt        # Python dependencies
├── vercel.json             # Vercel Django config (bom1, collectstatic, migrate)
├── render.yaml             # Optional Render blueprint
├── build.sh                # Optional Render/PaaS build script
├── Procfile                # Gunicorn process definition
├── .env.example            # Template for environment variables
├── README.md               # This guide
└── DOCUMENTATION.md        # Full technical & operational documentation
```

---

## Local Setup (Step-by-Step)

### Prerequisites
- Python **3.12+** (or 3.11+)
- `pip`
- Git

### 1. Clone the repository
```bash
git clone https://github.com/sarvzz12/AcademiConnect.git
cd AcademiConnect
```

### 2. Create and activate a virtual environment
**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Apply database migrations
*(Uses SQLite `db.sqlite3` automatically when neither `DATABASE_URL` nor `USE_MYSQL=True` is set.)*
```bash
python manage.py migrate
```

### 5. Seed demo accounts and sample data
```bash
python seed_data.py
```

### 6. Start the development server
```bash
python manage.py runserver
```

Open in your browser:
- **Portal:** http://127.0.0.1:8000/
- **Admin Panel:** http://127.0.0.1:8000/admin/

---

## Demo Accounts (Development / Seeded)

> Change these passwords immediately before using the platform with real students.

| Role | Username / Email | Default Password | Details |
|---|---|---|---|
| **Admin** | `admin` | Set by `ADMIN_PASSWORD` env var *(local default: `Admin@123`)* | Full Django Admin access (`/admin/`) |
| **Teacher** | `teacher@example.com` | `Teacher@123` | Dr. Arun Kumar (`EMP-CS-401`, Computer Science) |
| **Student (Can Chat)** | `student@example.com` | `Student@123` | Saravanan M (`23BIT001`, BSc IT - II Year) |
| **Student (Can Chat)** | `arun@example.com` | `Student@123` | Arun S (`23BIT002`, BSc IT - II Year) |
| **Student (View Only)** | `priya@example.com` | `Student@123` | Priya R (`23BIT003`, BSc IT - II Year) |
| **Student (View Only)** | `rahul@example.com` | `Student@123` | Rahul K (`23BIT004`, BSc IT - II Year) |

---

## Environment Variables

Copy `.env.example` for reference. **Never commit real secrets or `.env` files to Git.**

| Variable | Required in Prod? | Description |
|---|---|---|
| `SECRET_KEY` | **Yes** | Strong random Django secret key (50+ characters) |
| `DEBUG` | **Yes** | Set to `False` in production (`True` default for local dev) |
| `DATABASE_URL` | **Yes** *(for Postgres)* | Connection URI. On Supabase + Vercel, use the **Session pooler** URI (port `5432`, IPv4) |
| `ALLOWED_HOSTS` | Recommended | Comma-separated hostnames (`.vercel.app` & `VERCEL_URL` are auto-added on Vercel) |
| `CSRF_TRUSTED_ORIGINS` | Recommended | Comma-separated HTTPS origins (`https://*.vercel.app` is auto-added on Vercel) |
| `USE_MYSQL` | Optional | Set `True` to use MySQL instead of `DATABASE_URL` or SQLite |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Only if `USE_MYSQL=True` | MySQL connection parameters |
| `DB_CONN_MAX_AGE` | Optional | Defaults to `0` on Vercel (prevents pool exhaustion) and `60` otherwise |
| `SEED_DEMO_DATA` | Optional | Set `true` only on first deploy to run `seed_data.py` automatically; set `false` afterwards |
| `ADMIN_PASSWORD` | Optional | Password used when `seed_data.py` creates `admin` |
| `RESET_ADMIN_PASSWORD` | Optional (one-time) | Set `true` temporarily to reset existing `admin` password to `ADMIN_PASSWORD`, then set back to `false` |

---

## Production Deployment (Vercel + Supabase)

1. **Supabase Postgres**
   - Create a Postgres project (e.g. region `ap-south-1`, Mumbai).
   - Open **Connect → Direct (Connection string)** and switch to **Session pooler** (IPv4, `pooler.supabase.com:5432`).
   - Do **not** use the Direct IPv6 connection string on Vercel — it fails with `Network is unreachable`.
2. **Vercel**
   - Import the GitHub repository (`sarvzz12/AcademiConnect`). Framework Preset auto-detects **Django**.
   - Add the required Environment Variables (`SECRET_KEY`, `DEBUG=False`, `DATABASE_URL`, and optionally `SEED_DEMO_DATA=true` + `ADMIN_PASSWORD` for first boot).
   - Deploy. `vercel.json` automatically:
     - Runs in **`bom1` (Mumbai)** next to Supabase `ap-south-1`
     - Collects static files via WhiteNoise (`132` files)
     - Runs `python3 manage.py migrate --noinput`
     - Optionally runs `python3 seed_data.py` if `SEED_DEMO_DATA=true`
   - Once seeded, set `SEED_DEMO_DATA=false` for faster future builds.

Every subsequent `git push` to `main` automatically deploys to production.

---

## Admin Panel Workflow

1. Sign in at `/admin/` using the `admin` superuser account.
2. Under **Accounts**:
   - **Students → Add:** Fill in First name, Last name, Username, Email, Password, Confirm password, Student ID, Class, Academic year, and Department → click **Create student**.
   - **Teachers → Add:** Fill in First name, Last name, Username, Email, Password, Confirm password, Employee / Staff ID, Designation, Department, and Subjects → click **Create teacher**.
3. Passwords are always hashed using Django's `create_user()` / `set_password()` inside an atomic DB transaction.
4. Duplicate usernames, emails, student IDs, and employee IDs are caught cleanly with friendly validation errors.
5. Use the bulk actions dropdown on **Students** or **Teachers** to **Activate** or **Deactivate** accounts anytime.

---

## Testing

Run system checks and the automated test suite:

```bash
python manage.py check
python manage.py test accounts
```

The test suite verifies:
- Admin index displays only `Accounts → [Students, Teachers]` and `Authentication and Authorization → [Groups]`
- Combined Student & Teacher creation forms, CSRF enforcement, password hashing, duplicate validation, and login
- Read-only username display when editing students
- Server-side `403` enforcement for `View Only` students in Class Discussions
- Attachment-only `last_message` formatting and malicious file extension rejection

---

## Important Production Notes

- **Uploaded `media/` files on Vercel:** Vercel Functions have a read-only/ephemeral filesystem. User-uploaded files (assignment submissions, study materials, chat attachments, profile avatars) will not persist across deployments/instances on Vercel until wired to persistent object storage (such as **Supabase Storage**, **AWS S3**, or **Vercel Blob**).
- **Secrets:** Never commit `.env`, `db.sqlite3`, or passwords. Rotate `ADMIN_PASSWORD` / `SECRET_KEY` if ever exposed.

---

## Troubleshooting

- **`OperationalError: unable to open database file` on Vercel:** `DATABASE_URL` is missing or deployment wasn't redeployed after adding env vars. Add `DATABASE_URL` and trigger a redeploy.
- **`Network is unreachable` connecting to Supabase:** You used the IPv6-only Direct URI (`db.<ref>.supabase.co:5432`). Switch to the **Session pooler** URI (`pooler.supabase.com:5432`).
- **`EMAXCONNSESSION: max clients reached in session mode`:** Ensure `DB_CONN_MAX_AGE` is `0` on serverless (defaulted automatically when `VERCEL` env var is present in `settings.py`).
- **Avast / Antivirus SSL errors locally on Windows:**
  - For Vercel CLI / Node.js: `$env:NODE_OPTIONS="--use-system-ca"`
  - For Git push: `git -c http.sslBackend=schannel push origin main`
- **Forgot production `admin` password:** Temporarily set `ADMIN_PASSWORD=<new-password>` and `RESET_ADMIN_PASSWORD=true` in Vercel with `SEED_DEMO_DATA=true`, redeploy once, then set `RESET_ADMIN_PASSWORD=false`.

For complete architecture diagrams, database schemas, API contracts, security rules, and operations runbooks, see **[DOCUMENTATION.md](./DOCUMENTATION.md)**.
