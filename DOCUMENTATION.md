# AcademiConnect (AcademiaPulse) — Complete Technical Documentation

This document provides the full architectural, database, API, security, performance, and operational reference for **AcademiConnect** (internal Django project package: `academiapulse`).

For quick setup instructions, see [README.md](./README.md).

---

## Table of Contents

1. [System Architecture](#1-system-architecture)
2. [Database Schema & ER Diagram](#2-database-schema--er-diagram)
3. [Data Models Reference](#3-data-models-reference)
4. [URL Routes & API Reference](#4-url-routes--api-reference)
5. [Admin Account-Management Workflow](#5-admin-account-management-workflow)
6. [Class Discussions Permission & Security Model](#6-class-discussions-permission--security-model)
7. [File Upload Validation](#7-file-upload-validation)
8. [Security Architecture](#8-security-architecture)
9. [Production Performance Optimizations](#9-production-performance-optimizations)
10. [Deployment & Operations Guide](#10-deployment--operations-guide)
11. [Admin Password Reset Runbook](#11-admin-password-reset-runbook)
12. [Automated Test Suite](#12-automated-test-suite)
13. [Known Limitations & Roadmap](#13-known-limitations--roadmap)

---

## 1. System Architecture

```mermaid
flowchart LR
    User["Browser (Desktop / Tablet / Mobile)"] -->|HTTPS| Vercel["Vercel Serverless Python (bom1 - Mumbai)"]
    Vercel -->|WhiteNoise| Static["Collected Static Assets (/static/)"]
    Vercel -->|WSGI: academiapulse.wsgi:app| Django["Django 6.0 Application"]
    Django -->|IPv4 Session Pooler :5432 + SSL| Postgres["Supabase PostgreSQL 17 (ap-south-1)"]
    Django -->|Signed Cookie| Sessions["Client-Side Signed Session Cookie"]
```

### Design Principles
- **Modular Django apps:** Each domain (`accounts`, `announcements`, `tasks`, `assignments`, `materials`, `messaging`, `notifications`, `portal`) owns its models and views cleanly.
- **Role separation:** `accounts.User` handles authentication and shared user attributes; academic role-specific data lives in `StudentProfile` and `TeacherProfile`.
- **Single-page feel without SPA bloat:** Server-rendered Django templates styled with a custom responsive CSS design system (`static/css/style.css`), enhanced with targeted Vanilla JS AJAX calls (`fetch` + CSRF header).
- **Server-side authorization:** Every write action, API endpoint, and permission check is enforced on the backend.

---

## 2. Database Schema & ER Diagram

```mermaid
erDiagram
    User ||--o| StudentProfile : "has (when student)"
    User ||--o| TeacherProfile : "has (when teacher)"
    User ||--o{ Announcement : authors
    User ||--o{ Task : creates
    User ||--o{ Assignment : creates
    User ||--o{ Material : uploads
    User ||--o{ Notification : receives
    User ||--o{ AcademicGroup : moderates

    Task ||--o{ StudentTaskCompletion : tracks
    User ||--o{ StudentTaskCompletion : completes

    Assignment ||--o{ AssignmentSubmission : collects
    User ||--o{ AssignmentSubmission : submits

    AcademicGroup ||--o{ GroupMember : contains
    User ||--o{ GroupMember : joins
    AcademicGroup ||--o{ Message : holds
    User ||--o{ Message : sends
```

---

## 3. Data Models Reference

### `accounts`

#### `User` (extends `AbstractUser`)
Configured as `AUTH_USER_MODEL = 'accounts.User'`.

| Field | Type | Notes |
|---|---|---|
| `username`, `email`, `password`, `first_name`, `last_name` | Inherited | Standard Django auth fields (hashed passwords) |
| `is_active`, `is_staff`, `is_superuser` | Inherited | Account & Django admin flags |
| `is_teacher` | `BooleanField` | Default `False` |
| `is_student` | `BooleanField` | Default `False` |
| `phone` | `CharField(20)` | Nullable, optional |
| `department` | `CharField(100)` | Default `'Computer Science'` |
| `avatar` | `ImageField` | Uploaded to `media/avatars/`, optional |

Helpers: `get_full_name_or_username()`, `get_role_display()`.

#### `TeacherProfile` (`verbose_name = 'Teacher'`, `verbose_name_plural = 'Teachers'`)
| Field | Type | Notes |
|---|---|---|
| `user` | `OneToOneField(User)` | `on_delete=CASCADE`, `related_name='teacher_profile'` |
| `employee_id` | `CharField(50)` | `unique=True` |
| `designation` | `CharField(100)` | Default `'Assistant Professor'` |
| `department` | `CharField(100)` | Default `'Computer Science'` |
| `subjects` | `CharField(255)` | Comma-separated subjects |

#### `StudentProfile` (`verbose_name = 'Student'`, `verbose_name_plural = 'Students'`)
| Field | Type | Notes |
|---|---|---|
| `user` | `OneToOneField(User)` | `on_delete=CASCADE`, `related_name='student_profile'` |
| `student_id` | `CharField(50)` | `unique=True` |
| `class_name` | `CharField(100)` | Default `'BSc IT - II Year'` |
| `academic_year` | `CharField(20)` | Default `'2025-2026'` |
| `department` | `CharField(100)` | Default `'Computer Science'` |

---

### `announcements`

#### `Announcement` (ordered by `-created_at`)
| Field | Type | Notes |
|---|---|---|
| `title` | `CharField(200)` | Required |
| `content` | `TextField` | Required |
| `author` | `ForeignKey(User)` | `related_name='announcements'` |
| `target_class` | `CharField(100)` | Default `'BSc IT - II Year'` |
| `attachment` | `FileField` | `upload_to='announcements/'`, optional |
| `created_at`, `updated_at` | `DateTimeField` | Auto timestamps |

---

### `tasks`

#### `Task` (ordered by `deadline`)
| Field | Type | Notes |
|---|---|---|
| `title` | `CharField(200)` | Required |
| `description` | `TextField` | Task details |
| `subject` | `CharField(100)` | Default `'Java Programming'` |
| `target_class` | `CharField(100)` | Default `'BSc IT - II Year'` |
| `priority` | `CharField(10)` | `Low` \| `Medium` \| `High` |
| `deadline` | `DateTimeField` | Required |
| `attachment` | `FileField` | `upload_to='tasks/'`, optional |
| `created_by` | `ForeignKey(User)` | `related_name='created_tasks'` |
| `created_at` | `DateTimeField` | Auto timestamp |

#### `StudentTaskCompletion` (`unique_together: (task, student)`)
| Field | Type | Notes |
|---|---|---|
| `task` | `ForeignKey(Task)` | `related_name='completions'` |
| `student` | `ForeignKey(User)` | `related_name='task_completions'` |
| `is_completed` | `BooleanField` | Default `False` |
| `completed_at` | `DateTimeField` | Nullable |

---

### `assignments`

#### `Assignment` (ordered by `-created_at`)
| Field | Type | Notes |
|---|---|---|
| `title` | `CharField(200)` | Required |
| `subject` | `CharField(100)` | Default `'Java Programming'` |
| `description` | `TextField` | Assignment instructions |
| `target_class` | `CharField(100)` | Default `'BSc IT - II Year'` |
| `deadline` | `DateTimeField` | Required |
| `max_marks` | `PositiveIntegerField` | Default `100` (validated `> 0`) |
| `attachment` | `FileField` | `upload_to='assignments/'`, optional |
| `created_by` | `ForeignKey(User)` | `related_name='created_assignments'` |
| `created_at` | `DateTimeField` | Auto timestamp |

#### `AssignmentSubmission` (`unique_together: (assignment, student)`, ordered by `-submitted_at`)
| Field | Type | Notes |
|---|---|---|
| `assignment` | `ForeignKey(Assignment)` | `related_name='submissions'` |
| `student` | `ForeignKey(User)` | `related_name='submissions'` |
| `file` | `FileField` | `upload_to='submissions/'` |
| `submitted_at` | `DateTimeField` | Auto timestamp (updated on resubmission) |
| `status` | `CharField(20)` | `Submitted` \| `Under Review` \| `Reviewed` |
| `marks` | `PositiveIntegerField` | Nullable; validated `0 <= marks <= max_marks` |
| `feedback` | `TextField` | Default `''` |
| `reviewed_at` | `DateTimeField` | Nullable |

---

### `materials`

#### `Material` (ordered by `-created_at`)
| Field | Type | Notes |
|---|---|---|
| `title` | `CharField(200)` | Required |
| `subject` | `CharField(100)` | Default `'Java Programming'` |
| `description` | `TextField` | Optional |
| `target_class` | `CharField(100)` | Default `'BSc IT - II Year'` |
| `file` | `FileField` | `upload_to='materials/'` |
| `file_size` | `CharField(20)` | Human-formatted size (KB / MB) |
| `file_type` | `CharField(10)` | Uppercase extension (e.g. `PDF`) |
| `uploaded_by` | `ForeignKey(User)` | `related_name='uploaded_materials'` |
| `created_at` | `DateTimeField` | Auto timestamp |

---

### `messaging`

#### `AcademicGroup` (ordered by `-created_at`)
| Field | Type | Notes |
|---|---|---|
| `name` | `CharField(200)` | Default `'BSc IT - II Year'` |
| `description` | `TextField` | Room description |
| `target_class` | `CharField(100)` | Default `'BSc IT - II Year'` |
| `teacher` | `ForeignKey(User)` | `related_name='managed_groups'` |
| `created_at` | `DateTimeField` | Auto timestamp |

#### `GroupMember` (`unique_together: (group, student)`)
| Field | Type | Notes |
|---|---|---|
| `group` | `ForeignKey(AcademicGroup)` | `related_name='members'` |
| `student` | `ForeignKey(User)` | `related_name='group_memberships'` |
| `can_chat` | `BooleanField` | Default `False` (`View Only`) |
| `joined_at` | `DateTimeField` | Auto timestamp |

#### `Message` (ordered by `created_at`)
| Field | Type | Notes |
|---|---|---|
| `group` | `ForeignKey(AcademicGroup)` | `related_name='messages'` |
| `sender` | `ForeignKey(User)` | `related_name='sent_group_messages'` |
| `content` | `TextField` | Blank allowed when attachment is present |
| `attachment` | `FileField` | `upload_to='messages/'`, optional |
| `created_at`, `updated_at` | `DateTimeField` | Auto timestamps |

---

### `notifications`

#### `Notification` (ordered by `-created_at`)
| Field | Type | Notes |
|---|---|---|
| `user` | `ForeignKey(User)` | `related_name='notifications'` |
| `title` | `CharField(200)` | Required |
| `message` | `CharField(500)` | Required |
| `link` | `CharField(255)` | Relative target path |
| `notification_type` | `CharField(50)` | `announcement`, `task`, `assignment`, `submission`, `feedback`, `material`, `message`, `system` |
| `is_read` | `BooleanField` | Default `False` |
| `created_at` | `DateTimeField` | Auto timestamp |

---

## 4. URL Routes & API Reference

### HTML Pages

| Method | URL | Auth / Role | Purpose |
|---|---|---|---|
| `GET` | `/favicon.ico` | Public | Returns `204 No Content` (prevents 404 DB hits) |
| `GET` | `/` | Any | Redirects to `/dashboard/` |
| `GET/POST` | `/accounts/login/` | Public | Login using username **or** email (`iexact` safe lookup) |
| `GET` | `/accounts/logout/` | Any | Ends session and redirects to login |
| `GET/POST` | `/profile/` | Authenticated | View & edit profile + avatar (email uniqueness validated) |
| `GET` | `/dashboard/` | Authenticated | Role-based Teacher or Student dashboard |
| `GET` | `/students/` | Teacher | Students directory with search & chat-access toggle |
| `GET` | `/announcements/` | Authenticated | Announcements list with search & class filter |
| `POST` | `/announcements/create/` | Teacher | Publish announcement & notify target class |
| `GET` | `/announcements/<pk>/delete/` | Teacher (owner/superuser) | Delete announcement |
| `GET` | `/tasks/` | Authenticated | Tasks list with search, priority, and status filters |
| `POST` | `/tasks/create/` | Teacher | Create task & notify target class |
| `GET` | `/tasks/<pk>/delete/` | Teacher (owner/superuser) | Delete task |
| `GET` | `/assignments/` | Authenticated | Assignments list with search & subject filter |
| `POST` | `/assignments/create/` | Teacher | Create assignment (`max_marks > 0`) & notify target class |
| `POST` | `/assignments/<pk>/submit/` | Student | Upload/resubmit assignment & notify teacher |
| `GET` | `/submissions/` | Teacher | Submission tracking table with filters |
| `GET` | `/materials/` | Authenticated | Study materials with search, subject & file-type filters |
| `POST` | `/materials/upload/` | Teacher | Upload study material & notify target class |
| `GET` | `/materials/<pk>/delete/` | Teacher (owner/superuser) | Delete study material |
| `GET` | `/messages/` | Authenticated | Class Discussions UI (auto-creates teacher default group if needed; auto-joins students as `View Only`) |
| `GET` | `/notifications/` | Authenticated | Notification center |
| `GET/POST` | `/admin/` | Staff / Superuser | Streamlined Django Admin (`Students`, `Teachers`, `Groups`) |

### JSON API Endpoints

All API endpoints use **session authentication** and **CSRF protection** (`X-CSRFToken` header on `POST`).

| Method | Endpoint | Auth / Role | Request Params | Response / Errors |
|---|---|---|---|---|
| `POST` | `/api/chat-access/toggle/` | Teacher | `student_id`, `is_allowed` (`'true'`/`'false'`) | `{"success": true, "is_allowed": bool}` (`403` non-teacher) |
| `POST` | `/api/tasks/<pk>/toggle/` | Student | *(none)* | `{"success": true, "is_completed": bool, "status_display": str}` (`403` non-student) |
| `POST` | `/api/submissions/<pk>/grade/` | Teacher (owner) | `marks`, `feedback` | `{"success": true, "marks": int, "feedback": str, "status": "Reviewed"}` (`400` invalid/out-of-range marks, `403` non-teacher) |
| `GET` | `/api/messages/groups/` | Authenticated | *(none)* | `{"success": true, "groups": [{group_id, name, description, teacher_name, student_count, last_message, last_time, user_can_chat}]}` |
| `GET` | `/api/messages/group/<group_id>/` | Group member / Teacher / Superuser | *(none)* | `{"success": true, "group": {...}, "user_can_chat": bool, "messages": [...], "members": [...]}` (`members` populated for teachers only; `403` unauthorized) |
| `POST` | `/api/messages/send/` | Teacher (owner) / Superuser / Student with `can_chat=True` | `group_id`, `content`, optional `attachment` | `{"success": true, "message": {...}}` (`400` empty or invalid file; `403` if student is View Only or unauthorized) |
| `POST` | `/api/messages/permission/toggle/` | Teacher (owner) | `group_id`, `student_id`, `can_chat` (`'true'`/`'false'`) | `{"success": true, "can_chat": bool}` (`403` non-teacher) |
| `POST` | `/api/notifications/<pk>/read/` | Owner | *(none)* | `{"success": true}` |
| `POST` | `/api/notifications/read-all/` | Authenticated | *(none)* | `{"success": true}` |

---

## 5. Admin Account-Management Workflow

### Design Goal
Admins should think in terms of **Students** and **Teachers**, not raw `User` + `Profile` tables.

```text
ACCOUNTS
  ├── Students   (Add / Change)
  └── Teachers   (Add / Change)

AUTHENTICATION AND AUTHORIZATION
  └── Groups     (Add / Change)
```

### How It Works Internally
- `CustomUserAdmin.has_module_permission()` returns `False`, hiding `Users` from the Admin index without removing the `User` model or breaking authentication/FKs.
- `StudentProfile` defines `verbose_name = 'Student'`, `verbose_name_plural = 'Students'`.
- `TeacherProfile` defines `verbose_name = 'Teacher'`, `verbose_name_plural = 'Teachers'`.
- `StudentProfileAdmin` and `TeacherProfileAdmin` override `add_view` / `change_view` to redirect to custom CSRF-protected combined views (`templates/admin/accounts/student_form.html` and `teacher_form.html`).
- `StudentCreationForm` and `TeacherCreationForm` wrap `User.objects.create_user(...)` and `Profile.objects.create(...)` in `transaction.atomic()`, preventing orphaned `User` rows on error.
- Edit forms display the account's `username` read-only, allow optional password reset (`set_password()`), and validate unique email / `student_id` / `employee_id`.
- Bulk actions **Activate selected accounts** and **Deactivate selected accounts** toggle `user.is_active`.

---

## 6. Class Discussions Permission & Security Model

```text
Class Discussion (AcademicGroup)
├── Teacher (owner)          → Read ✓ | Send ✓ | Attach ✓ | Toggle member permissions ✓
├── Superuser                → Read ✓ | Send ✓ | Attach ✓
├── Student (can_chat=True)  → Read ✓ | Send ✓ | Attach ✓
└── Student (can_chat=False) → Read ✓ | Send ✗ (403) | Attach ✗ (403)
```

- Removing chat permission does **not** remove the student from the group — they remain a member and see all messages and attachments.
- Newly joined students default to `can_chat = False` (`View Only`).
- The frontend hides the input bar and displays a clear lock banner for View Only users, **and** `api_send_group_message` independently checks `GroupMember.can_chat` in the database, returning `403 Forbidden` on any unauthorized POST.
- All user-generated text in `templates/messaging/chat.html` is escaped via `escapeHtml()` before insertion into the DOM to prevent XSS, and click handlers pass numeric IDs instead of interpolated strings.

---

## 7. File Upload Validation

Implemented in [`portal/validators.py`](./portal/validators.py):

| Context | Allowed Extensions | Max Size |
|---|---|---|
| Academic files (`announcements`, `tasks`, `assignments`) | `.pdf`, `.doc`, `.docx`, `.ppt`, `.pptx`, `.xls`, `.xlsx`, `.txt`, `.zip`, `.jpg`, `.jpeg`, `.png` | 10 MB |
| Assignment submissions | Same as Academic files | 15 MB |
| Study materials | Same as Academic files | 20 MB |
| Class Discussion attachments | `.pdf`, `.doc`, `.docx`, `.jpg`, `.jpeg`, `.png` | 5 MB |
| Profile avatars | `.jpg`, `.jpeg`, `.png`, `.webp` | 5 MB |

Disallowed extensions (e.g., `.exe`, `.py`, `.sh`, `.js`, `.php`) and oversized files are rejected server-side with clear error messages.

---

## 8. Security Architecture

- **Password hashing:** Always via Django's `create_user()` / `set_password()` (PBKDF2). Minimum length validator: `6`.
- **CSRF protection:** `CsrfViewMiddleware` enabled globally; every POST form includes `{% csrf_token %}`; admin combined views use `@method_decorator(csrf_protect)`.
- **Production cookie & header hardening** (enabled when `DEBUG=False`):
  - `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')`
  - `SESSION_COOKIE_SECURE = True`, `CSRF_COOKIE_SECURE = True`
  - `SESSION_COOKIE_HTTPONLY = True`
  - `SECURE_CONTENT_TYPE_NOSNIFF = True`
  - `X_FRAME_OPTIONS = 'DENY'`
- **Dynamic host & origin allowances:** `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` read from env and auto-include `VERCEL_URL`, `VERCEL_PROJECT_PRODUCTION_URL`, `.vercel.app`, and `RENDER_EXTERNAL_HOSTNAME`.
- **XSS prevention:** Auto-escaping in Django templates + `escapeHtml()` helper for dynamic JS rendering in Class Discussions.
- **No secrets in Git:** `.gitignore` excludes `.env`, `*.sqlite3`, `staticfiles/`, and `media/`.

---

## 9. Production Performance Optimizations

After deploying to Vercel + Supabase Postgres, initial live benchmarks showed **3–4.2s page loads** and intermittent **`500` errors** (`FATAL: (EMAXCONNSESSION) max clients reached in session mode - max clients are limited to pool_size: 15`). The following fixes dropped every route to **~0.22–0.27s** with **zero errors**:

1. **Eliminated pool exhaustion (`academiapulse/settings.py`):**
   - `DB_CONN_MAX_AGE` defaults to `0` on Vercel (`conn_health_checks=True`, `connect_timeout=10`, `DISABLE_SERVER_SIDE_CURSORS=True`) so serverless invocations release Supabase Session Pooler connections immediately after each request.
2. **Eliminated session DB query (`academiapulse/settings.py`):**
   - Enabled `SESSION_ENGINE = 'django.contrib.sessions.backends.signed_cookies'` on Vercel so authenticated requests skip an extra session table lookup.
3. **Co-located compute & database (`vercel.json`):**
   - Pinned `"regions": ["bom1"]` (Mumbai) to match Supabase `ap-south-1` (Mumbai).
4. **Eliminated `/favicon.ico` 404 DB hits (`academiapulse/urls.py`):**
   - Returns `204 No Content` immediately without running auth/DB queries.
5. **Reduced `global_context` queries (`portal/context_processors.py`):**
   - Removed unused `recent_notifications` query and skipped unread count queries on `/admin/` and `/api/`.
6. **Eliminated N+1 queries across all views:**
   - `announcements`: `select_related('author')` + in-memory class facets when unfiltered.
   - `tasks`: `select_related('created_by')`, `annotate(Count('completions', filter=Q(...)))` for teachers, single batched `completion_map` dict for students.
   - `assignments`: `select_related('created_by')`, `annotate()` counts for teachers, single batched `submission_map` dict for students.
   - `materials`: `select_related('uploaded_by')` + combined facet query.
   - `messaging`: `select_related('teacher')`, `annotate(student_count=Count('members'))`, DB-agnostic `Subquery`/`OuterRef` for latest message per group, single `GroupMember` lookup per thread call.
   - `portal/views.py`: Annotated assignment deadlines for teachers and batched submission map + `select_related` for students.
7. **Reduced chat polling load (`templates/messaging/chat.html`):**
   - Interval raised from `5s` (2 endpoints) to `12s` (active thread only), paused automatically when `document.hidden` is true.

### Verified Live Benchmark (Before → After)

| Route | Before | After |
|---|---|---|
| `/dashboard/` | `4.21s` (`200`) | **`0.27s`** (`200`) |
| `/announcements/` | `2.95s` (`200`) | **`0.22s`** (`200`) |
| `/assignments/` | `4.07s` (`200`) | **`0.25s`** (`200`) |
| `/tasks/` | `1.22s` (`500`) | **`0.24s`** (`200`) |
| `/materials/` | `1.72s` (`500`) | **`0.25s`** (`200`) |
| `/messages/` | `1.30s` (`500`) | **`0.23s`** (`200`) |
| `/api/messages/groups/` | `1.55s` (`500`) | **`0.24s`** (`200`) |
| `/api/messages/group/1/` | `1.84s` (`500`) | **`0.23s`** (`200`) |

---

## 10. Deployment & Operations Guide

### Current Live Environment
- **Vercel Project:** `academiconnect` (`https://academiconnect-ten.vercel.app`, team `saravanan-crs-projects`, region `bom1`)
- **Supabase Project:** `academic-connect` (`hantfjacwavvvrncmiyz`, PostgreSQL 17, region `ap-south-1`)
- **GitHub Branch:** `sarvzz12/AcademiConnect` (`main`) — pushes auto-deploy to production

### Vercel Build Pipeline (`vercel.json`)
```bash
python3 manage.py collectstatic --noinput && \
if [ -n "$DATABASE_URL" ]; then \
  python3 manage.py migrate --noinput && \
  if [ "$SEED_DEMO_DATA" = "true" ]; then \
    python3 seed_data.py; \
  fi; \
fi
```

### Local CLI Commands (Windows with Avast SSL Inspection)
If Avast Web Shield causes TLS errors locally:
- **Git push:** `git -c http.sslBackend=schannel push origin main`
- **Vercel CLI:** `$env:NODE_OPTIONS="--use-system-ca"; npx vercel ...`

Useful commands:
```powershell
# List deployments
$env:NODE_OPTIONS="--use-system-ca"
npx vercel --scope saravanan-crs-projects ls academiconnect --non-interactive

# List environment variable names
npx vercel --scope saravanan-crs-projects env ls --project academiconnect --non-interactive

# View runtime logs
npx vercel --scope saravanan-crs-projects logs --deployment <deployment-url> --limit 50
```

### Recommended Post-Setup Cleanup
- Set `SEED_DEMO_DATA=false` in Vercel Environment Variables once initial seeding is confirmed (speeds up subsequent deploys).

---

## 11. Admin Password Reset Runbook

Because `ADMIN_PASSWORD` is stored as a hidden Secret in Vercel and `seed_data.py` only sets the password when `admin` is newly created, use the built-in one-time reset flag if you ever forget the admin password:

1. Ensure `SEED_DEMO_DATA=true` temporarily in Vercel Production env vars.
2. Update `ADMIN_PASSWORD` to a new strong password in Vercel Production env vars.
3. Set `RESET_ADMIN_PASSWORD=true` in Vercel Production env vars.
4. Trigger a Production redeploy (`Deployments → Redeploy`).
5. Confirm login works at `/admin/`.
6. Immediately set `RESET_ADMIN_PASSWORD=false` (and `SEED_DEMO_DATA=false`) in Vercel so future deploys never overwrite password changes made inside `/admin/`.

---

## 12. Automated Test Suite

Located in [`accounts/tests.py`](./accounts/tests.py). Run with:

```bash
python manage.py check
python manage.py test accounts
```

| Test Class | Test Case | Verifies |
|---|---|---|
| `AdminAccountWorkflowTests` | `test_admin_index_shows_only_students_teachers_and_groups` | Only `Students`, `Teachers`, and `Groups` appear on `/admin/` |
| `AdminAccountWorkflowTests` | `test_create_student_workflow_and_login` | Atomic creation, flags, password hashing, CSRF, login, duplicate `student_id` rejection |
| `AdminAccountWorkflowTests` | `test_create_teacher_workflow_and_login` | Atomic creation, flags, password hashing, CSRF, login |
| `AdminAccountWorkflowTests` | `test_password_mismatch_shows_form_error` | Mismatched passwords rejected cleanly |
| `AdminAccountWorkflowTests` | `test_edit_student_displays_readonly_username` | Edit form renders read-only username instead of blank input |
| `GroupChatPermissionTests` | `test_permissions_enforced_server_side` | Teacher & `can_chat=True` post (`200`); `can_chat=False` reads (`200`) but send returns `403` |
| `GroupChatPermissionTests` | `test_attachment_only_last_message_label` | Empty-text attachment message displays `'Attached File'` |
| `GroupChatPermissionTests` | `test_chat_rejects_executable_attachment` | `.exe` upload rejected with `400` |
| `FileValidatorTests` | `test_rejects_disallowed_extensions` | `.py` rejected; `.pdf` accepted |

---

## 13. Known Limitations & Roadmap

1. **Persistent media storage:** User-uploaded files (`media/`) are not persisted across Vercel Serverless invocations. Recommended upgrade: integrate **Supabase Storage** (or **S3 / R2 / Vercel Blob**) using `django-storages`.
2. **Real-time messaging:** Class Discussions currently use `12s` smart HTTP polling (pauses when tab is hidden). For instant delivery at scale, consider Supabase Realtime or WebSockets.
3. **Delete actions:** Announcement/task/material delete endpoints currently work via `GET` links with JS `confirm()`. Converting them to `POST` forms with CSRF tokens is recommended as a hardening upgrade.
4. **Password reset emails:** The login screen's "Forgot Password?" link currently instructs users to contact an admin; wire up Django's email password-reset flow when SMTP is configured.
5. **No React / DRF dependency:** Intentional architecture choice for simplicity and fast server-rendered delivery.
