"""
accounts/forms.py
-----------------
Combined admin forms for creating/editing Students and Teachers.
These are used inside the custom ModelAdmin classes in admin.py.
"""

from collections import Counter
import re

from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import User, StudentProfile, TeacherProfile


# ---------------------------------------------------------------------------
# Automatic ID generators
# ---------------------------------------------------------------------------

_STUDENT_ID_RE = re.compile(r'^(?P<prefix>\d{2}[A-Za-z]+[-_]?)(?P<num>\d+)$')
_EMPLOYEE_ID_RE = re.compile(r'^(?P<prefix>[A-Za-z][A-Za-z_-]*?[-_]?)(?P<num>\d+)$')


def _generate_next_id(existing_ids, pattern, default_prefix, default_width=3, default_start=1):
    """Return the next collision-free sequential ID based on existing records."""
    existing_lower = {v.lower() for v in existing_ids if v}
    matches = []
    for raw in existing_ids:
        if not raw:
            continue
        m = pattern.match(raw.strip())
        if m:
            prefix = m.group('prefix').upper()
            num_str = m.group('num')
            matches.append((prefix, int(num_str), len(num_str)))

    if matches:
        prefix_counts = Counter(p for p, _, _ in matches)
        chosen_prefix = prefix_counts.most_common(1)[0][0]
        prefix_matches = [(n, w) for p, n, w in matches if p == chosen_prefix]
        next_num = max(n for n, _ in prefix_matches) + 1
        width = max(w for _, w in prefix_matches)
    else:
        chosen_prefix = default_prefix
        next_num = default_start
        width = default_width

    while True:
        candidate = f'{chosen_prefix}{next_num:0{width}d}'
        if candidate.lower() not in existing_lower:
            return candidate
        next_num += 1


def generate_next_student_id():
    """Generate the next sequential Student ID (e.g. 23BIT005 or 26BIT001)."""
    existing = list(StudentProfile.objects.values_list('student_id', flat=True))
    default_prefix = f'{timezone.now().year % 100:02d}BIT'
    return _generate_next_id(existing, _STUDENT_ID_RE, default_prefix, default_width=3, default_start=1)


def generate_next_employee_id():
    """Generate the next sequential Teacher/Staff ID (e.g. EMP-CS-402 or EMP-CS-001)."""
    existing = list(TeacherProfile.objects.values_list('employee_id', flat=True))
    return _generate_next_id(existing, _EMPLOYEE_ID_RE, 'EMP-CS-', default_width=3, default_start=1)


def _derive_unique_username(email, fallback_id):
    """Derive a unique internal Django username from email (users log in with email or ID)."""
    base = (email or fallback_id or 'user').strip().lower()
    candidate = base[:150]
    suffix = 1
    while User.objects.filter(username__iexact=candidate).exists():
        extra = f'_{suffix}'
        candidate = f'{base[:150 - len(extra)]}{extra}'
        suffix += 1
    return candidate


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

class _PasswordMixin(forms.Form):
    """Re-usable password fields with confirmation."""

    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Enter password'}),
        help_text='Minimum 6 characters.',
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Confirm password'}),
        label='Confirm password',
    )

    def clean(self):
        cleaned = super().clean()
        pw1 = cleaned.get('password')
        pw2 = cleaned.get('confirm_password')
        if pw1 and pw2 and pw1 != pw2:
            raise ValidationError({'confirm_password': 'Passwords do not match.'})
        if pw1:
            try:
                validate_password(pw1)
            except ValidationError as e:
                raise ValidationError({'password': list(e.messages)})
        return cleaned


# ---------------------------------------------------------------------------
# Student forms
# ---------------------------------------------------------------------------

class StudentCreationForm(_PasswordMixin, forms.Form):
    """Form for creating a brand-new student User + StudentProfile in one go."""

    # -- Auth User fields --
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField(
        required=True,
        help_text='Used for login (along with Student ID).',
    )

    # -- StudentProfile fields --
    student_id = forms.CharField(
        max_length=50,
        label='Student ID',
        required=False,
        help_text='Auto-generated automatically. You may keep this ID, leave blank to regenerate, or enter a custom ID.',
    )
    class_name = forms.CharField(max_length=100, initial='BSc IT - II Year', label='Class')
    academic_year = forms.CharField(max_length=20, initial='2025-2026', label='Academic year')
    department = forms.CharField(max_length=100, initial='Computer Science')

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError(f'Email "{email}" is already registered.')
        return email

    def clean_student_id(self):
        sid = self.cleaned_data.get('student_id', '').strip()
        if not sid:
            return generate_next_student_id()
        if StudentProfile.objects.filter(student_id__iexact=sid).exists():
            raise ValidationError(f'Student ID "{sid}" already exists.')
        return sid

    def save(self):
        cd = self.cleaned_data
        internal_username = _derive_unique_username(cd['email'], cd['student_id'])
        with transaction.atomic():
            user = User.objects.create_user(
                username=internal_username,
                email=cd['email'],
                password=cd['password'],
                first_name=cd['first_name'].strip(),
                last_name=cd['last_name'].strip(),
                is_student=True,
                is_teacher=False,
                is_active=True,
                department=cd.get('department', 'Computer Science').strip(),
            )
            StudentProfile.objects.create(
                user=user,
                student_id=cd['student_id'],
                class_name=cd.get('class_name', 'BSc IT - II Year').strip(),
                academic_year=cd.get('academic_year', '2025-2026').strip(),
                department=cd.get('department', 'Computer Science').strip(),
            )
        return user


class StudentChangeForm(forms.Form):
    """Form for editing an existing student's details (without resetting password)."""

    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField(required=False)
    is_active = forms.BooleanField(required=False, label='Account active')

    # StudentProfile
    student_id = forms.CharField(max_length=50, label='Student ID')
    class_name = forms.CharField(max_length=100, label='Class')
    academic_year = forms.CharField(max_length=20, label='Academic year')
    department = forms.CharField(max_length=100)

    # Optional password reset
    new_password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        label='New password',
        help_text='Leave blank to keep the current password.',
    )
    confirm_new_password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        label='Confirm new password',
    )

    def __init__(self, *args, user_instance=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._user_instance = user_instance

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip()
        if email and self._user_instance:
            qs = User.objects.filter(email=email).exclude(pk=self._user_instance.pk)
            if qs.exists():
                raise ValidationError(f'Email "{email}" is already used by another account.')
        return email

    def clean_student_id(self):
        sid = self.cleaned_data['student_id']
        if self._user_instance and hasattr(self._user_instance, 'student_profile'):
            qs = StudentProfile.objects.filter(student_id=sid).exclude(
                pk=self._user_instance.student_profile.pk
            )
        else:
            qs = StudentProfile.objects.filter(student_id=sid)
        if qs.exists():
            raise ValidationError(f'Student ID "{sid}" is already used by another profile.')
        return sid

    def clean(self):
        cleaned = super().clean()
        pw1 = cleaned.get('new_password')
        pw2 = cleaned.get('confirm_new_password')
        if pw1 and pw1 != pw2:
            raise ValidationError({'confirm_new_password': 'Passwords do not match.'})
        if pw1:
            try:
                validate_password(pw1)
            except ValidationError as e:
                raise ValidationError({'new_password': list(e.messages)})
        return cleaned

    def save(self, user):
        cd = self.cleaned_data
        user.first_name = cd['first_name']
        user.last_name = cd['last_name']
        user.email = cd.get('email', '')
        user.is_active = cd.get('is_active', True)
        user.department = cd.get('department', user.department)
        if cd.get('new_password'):
            user.set_password(cd['new_password'])
        user.save()

        profile, _ = StudentProfile.objects.get_or_create(user=user)
        profile.student_id = cd['student_id']
        profile.class_name = cd['class_name']
        profile.academic_year = cd['academic_year']
        profile.department = cd['department']
        profile.save()
        return user


# ---------------------------------------------------------------------------
# Teacher / Staff forms
# ---------------------------------------------------------------------------

class TeacherCreationForm(_PasswordMixin, forms.Form):
    """Form for creating a brand-new teacher User + TeacherProfile in one go."""

    # -- Auth User fields --
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField(
        required=True,
        help_text='Used for login (along with Employee / Staff ID).',
    )

    # -- TeacherProfile fields --
    employee_id = forms.CharField(
        max_length=50,
        label='Employee / Staff ID',
        required=False,
        help_text='Auto-generated automatically. You may keep this ID, leave blank to regenerate, or enter a custom ID.',
    )
    designation = forms.CharField(max_length=100, initial='Assistant Professor')
    department = forms.CharField(max_length=100, initial='Computer Science')
    subjects = forms.CharField(
        max_length=255,
        initial='General',
        required=False,
        help_text='Comma-separated list of subjects taught.',
    )

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError(f'Email "{email}" is already registered.')
        return email

    def clean_employee_id(self):
        eid = self.cleaned_data.get('employee_id', '').strip()
        if not eid:
            return generate_next_employee_id()
        if TeacherProfile.objects.filter(employee_id__iexact=eid).exists():
            raise ValidationError(f'Employee ID "{eid}" already exists.')
        return eid

    def save(self):
        cd = self.cleaned_data
        internal_username = _derive_unique_username(cd['email'], cd['employee_id'])
        with transaction.atomic():
            user = User.objects.create_user(
                username=internal_username,
                email=cd['email'],
                password=cd['password'],
                first_name=cd['first_name'].strip(),
                last_name=cd['last_name'].strip(),
                is_teacher=True,
                is_student=False,
                is_active=True,
                department=cd.get('department', 'Computer Science').strip(),
            )
            TeacherProfile.objects.create(
                user=user,
                employee_id=cd['employee_id'],
                designation=cd.get('designation', 'Assistant Professor').strip(),
                department=cd.get('department', 'Computer Science').strip(),
                subjects=cd.get('subjects', 'General').strip(),
            )
        return user


class TeacherChangeForm(forms.Form):
    """Form for editing an existing teacher's details."""

    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField(required=False)
    is_active = forms.BooleanField(required=False, label='Account active')

    # TeacherProfile
    employee_id = forms.CharField(max_length=50, label='Employee / Staff ID')
    designation = forms.CharField(max_length=100)
    department = forms.CharField(max_length=100)
    subjects = forms.CharField(max_length=255, required=False)

    # Optional password reset
    new_password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        label='New password',
        help_text='Leave blank to keep the current password.',
    )
    confirm_new_password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        label='Confirm new password',
    )

    def __init__(self, *args, user_instance=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._user_instance = user_instance

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip()
        if email and self._user_instance:
            qs = User.objects.filter(email=email).exclude(pk=self._user_instance.pk)
            if qs.exists():
                raise ValidationError(f'Email "{email}" is already used by another account.')
        return email

    def clean_employee_id(self):
        eid = self.cleaned_data['employee_id']
        if self._user_instance and hasattr(self._user_instance, 'teacher_profile'):
            qs = TeacherProfile.objects.filter(employee_id=eid).exclude(
                pk=self._user_instance.teacher_profile.pk
            )
        else:
            qs = TeacherProfile.objects.filter(employee_id=eid)
        if qs.exists():
            raise ValidationError(f'Employee ID "{eid}" is already used by another profile.')
        return eid

    def clean(self):
        cleaned = super().clean()
        pw1 = cleaned.get('new_password')
        pw2 = cleaned.get('confirm_new_password')
        if pw1 and pw1 != pw2:
            raise ValidationError({'confirm_new_password': 'Passwords do not match.'})
        if pw1:
            try:
                validate_password(pw1)
            except ValidationError as e:
                raise ValidationError({'new_password': list(e.messages)})
        return cleaned

    def save(self, user):
        cd = self.cleaned_data
        user.first_name = cd['first_name']
        user.last_name = cd['last_name']
        user.email = cd.get('email', '')
        user.is_active = cd.get('is_active', True)
        user.department = cd.get('department', user.department)
        if cd.get('new_password'):
            user.set_password(cd['new_password'])
        user.save()

        profile, _ = TeacherProfile.objects.get_or_create(user=user)
        profile.employee_id = cd['employee_id']
        profile.designation = cd['designation']
        profile.department = cd['department']
        profile.subjects = cd.get('subjects', '')
        profile.save()
        return user
