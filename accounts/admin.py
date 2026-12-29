"""
accounts/admin.py
-----------------
Full admin registration for:
  • accounts.User
  • accounts.StudentProfile
  • accounts.TeacherProfile

Provides combined single-form workflows for creating Students and
Teachers without requiring separate User + Profile steps.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from django.urls import path
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect

from .models import User, StudentProfile, TeacherProfile
from .forms import (
    StudentCreationForm,
    StudentChangeForm,
    TeacherCreationForm,
    TeacherChangeForm,
    generate_next_student_id,
    generate_next_employee_id,
)


# ---------------------------------------------------------------------------
# Inline admins  (shown inside User change page)
# ---------------------------------------------------------------------------

class StudentProfileInline(admin.StackedInline):
    model = StudentProfile
    can_delete = False
    verbose_name = 'Student Profile'
    verbose_name_plural = 'Student Profile'
    extra = 0
    fields = ('student_id', 'class_name', 'academic_year', 'department')


class TeacherProfileInline(admin.StackedInline):
    model = TeacherProfile
    can_delete = False
    verbose_name = 'Teacher Profile'
    verbose_name_plural = 'Teacher Profile'
    extra = 0
    fields = ('employee_id', 'designation', 'department', 'subjects')


# ---------------------------------------------------------------------------
# User admin (extends Django's default)
# ---------------------------------------------------------------------------

@admin.register(User)
class CustomUserAdmin(BaseUserAdmin):
    """
    Admin for the custom User model.
    Hidden from main admin index navigation to streamline account management via Students and Teachers.
    """

    def has_module_permission(self, request):
        # Hide Users from the main admin homepage list
        return False


    # List view
    list_display = (
        'username', 'email', 'full_name', 'role_badge',
        'is_active', 'is_staff', 'date_joined',
    )
    list_filter = ('is_teacher', 'is_student', 'is_active', 'is_staff', 'department')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('-date_joined',)

    # Fieldsets for the change (edit) form
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'email', 'phone', 'avatar')}),
        ('Role & department', {'fields': ('is_teacher', 'is_student', 'department')}),
        ('Permissions', {
            'fields': (
                'is_active', 'is_staff', 'is_superuser',
                'groups', 'user_permissions',
            ),
            'classes': ('collapse',),
        }),
        ('Important dates', {'fields': ('last_login', 'date_joined'), 'classes': ('collapse',)}),
    )

    # Fieldsets for the add form
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'username', 'first_name', 'last_name', 'email',
                'is_teacher', 'is_student', 'department',
                'password1', 'password2',
            ),
        }),
    )

    # Auto-show the correct profile inline based on role flags
    def get_inlines(self, request, obj=None):
        if obj is None:
            return []
        inlines = []
        if obj.is_student:
            inlines.append(StudentProfileInline)
        if obj.is_teacher:
            inlines.append(TeacherProfileInline)
        return inlines

    # -- Custom display columns --

    @admin.display(description='Full name')
    def full_name(self, obj):
        return obj.get_full_name_or_username()

    @admin.display(description='Role')
    def role_badge(self, obj):
        if obj.is_teacher:
            return format_html(
                '<span style="background:#2563eb;color:#fff;padding:2px 8px;'
                'border-radius:4px;font-size:11px;">Teacher</span>'
            )
        elif obj.is_student:
            return format_html(
                '<span style="background:#16a34a;color:#fff;padding:2px 8px;'
                'border-radius:4px;font-size:11px;">Student</span>'
            )
        return format_html(
            '<span style="background:#6b7280;color:#fff;padding:2px 8px;'
            'border-radius:4px;font-size:11px;">Admin</span>'
        )


# ---------------------------------------------------------------------------
# Student Profile admin  (dedicated section with combined-create workflow)
# ---------------------------------------------------------------------------

@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    """
    Admin for StudentProfile.
    Overrides 'add' view to use a combined User + StudentProfile form.
    """

    list_display = (
        'student_id', 'full_name_link', 'username', 'email',
        'class_name', 'academic_year', 'department', 'is_active_badge',
    )
    list_filter = ('class_name', 'academic_year', 'department')
    search_fields = (
        'student_id', 'user__username', 'user__first_name',
        'user__last_name', 'user__email',
    )
    ordering = ('student_id',)
    readonly_fields = ('user',)
    actions = ['activate_accounts', 'deactivate_accounts']

    @admin.action(description='Activate selected student accounts')
    def activate_accounts(self, request, queryset):
        updated = User.objects.filter(student_profile__in=queryset).update(is_active=True)
        self.message_user(request, f'{updated} student account(s) activated.')

    @admin.action(description='Deactivate selected student accounts')
    def deactivate_accounts(self, request, queryset):
        updated = User.objects.filter(student_profile__in=queryset).update(is_active=False)
        self.message_user(request, f'{updated} student account(s) deactivated.')

    # Hide default Django add/change forms — we use custom views
    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path('add-student/', self.admin_site.admin_view(self.add_student_view),
                 name='accounts_student_add'),
            path('<int:pk>/change-student/', self.admin_site.admin_view(self.change_student_view),
                 name='accounts_student_change'),
        ]
        return custom + urls

    def add_view(self, request, form_url='', extra_context=None):
        return redirect('admin:accounts_student_add')

    def change_view(self, request, object_id, form_url='', extra_context=None):
        return redirect('admin:accounts_student_change', pk=object_id)

    # -- Custom combined add view --

    @method_decorator(csrf_protect)
    def add_student_view(self, request):
        if request.method == 'POST':
            form = StudentCreationForm(request.POST)
            if form.is_valid():
                user = form.save()
                messages.success(
                    request,
                    f'Student "{user.get_full_name_or_username()}" created successfully.'
                )
                return redirect('admin:accounts_studentprofile_changelist')
        else:
            form = StudentCreationForm(initial={'student_id': generate_next_student_id()})

        context = {
            **self.admin_site.each_context(request),
            'title': 'Add Student',
            'form': form,
            'opts': self.model._meta,
            'has_permission': True,
        }
        return render(request, 'admin/accounts/student_form.html', context)

    # -- Custom combined change view --

    @method_decorator(csrf_protect)
    def change_student_view(self, request, pk):
        profile = get_object_or_404(StudentProfile, pk=pk)
        user = profile.user
        initial = {
            'first_name': user.first_name,
            'last_name': user.last_name,
            'email': user.email,
            'is_active': user.is_active,
            'student_id': profile.student_id,
            'class_name': profile.class_name,
            'academic_year': profile.academic_year,
            'department': profile.department,
        }
        if request.method == 'POST':
            form = StudentChangeForm(request.POST, user_instance=user)
            if form.is_valid():
                form.save(user)
                messages.success(
                    request,
                    f'Student "{user.get_full_name_or_username()}" updated successfully.'
                )
                return redirect('admin:accounts_studentprofile_changelist')
        else:
            form = StudentChangeForm(initial=initial, user_instance=user)

        context = {
            **self.admin_site.each_context(request),
            'title': f'Edit Student – {user.get_full_name_or_username()}',
            'form': form,
            'profile': profile,
            'opts': self.model._meta,
            'has_permission': True,
        }
        return render(request, 'admin/accounts/student_form.html', context)

    # -- Display helpers --

    @admin.display(description='Full Name')
    def full_name_link(self, obj):
        return obj.user.get_full_name_or_username()

    @admin.display(description='Username')
    def username(self, obj):
        return obj.user.username

    @admin.display(description='Email')
    def email(self, obj):
        return obj.user.email

    @admin.display(description='Active', boolean=True)
    def is_active_badge(self, obj):
        return obj.user.is_active


# ---------------------------------------------------------------------------
# Teacher Profile admin  (dedicated section with combined-create workflow)
# ---------------------------------------------------------------------------

@admin.register(TeacherProfile)
class TeacherProfileAdmin(admin.ModelAdmin):
    """
    Admin for TeacherProfile.
    Overrides 'add' view to use a combined User + TeacherProfile form.
    """

    list_display = (
        'employee_id', 'full_name_link', 'username', 'email',
        'designation', 'department', 'is_active_badge',
    )
    list_filter = ('designation', 'department')
    search_fields = (
        'employee_id', 'user__username', 'user__first_name',
        'user__last_name', 'user__email',
    )
    ordering = ('employee_id',)
    readonly_fields = ('user',)
    actions = ['activate_accounts', 'deactivate_accounts']

    @admin.action(description='Activate selected teacher accounts')
    def activate_accounts(self, request, queryset):
        updated = User.objects.filter(teacher_profile__in=queryset).update(is_active=True)
        self.message_user(request, f'{updated} teacher account(s) activated.')

    @admin.action(description='Deactivate selected teacher accounts')
    def deactivate_accounts(self, request, queryset):
        updated = User.objects.filter(teacher_profile__in=queryset).update(is_active=False)
        self.message_user(request, f'{updated} teacher account(s) deactivated.')

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path('add-teacher/', self.admin_site.admin_view(self.add_teacher_view),
                 name='accounts_teacher_add'),
            path('<int:pk>/change-teacher/', self.admin_site.admin_view(self.change_teacher_view),
                 name='accounts_teacher_change'),
        ]
        return custom + urls

    def add_view(self, request, form_url='', extra_context=None):
        return redirect('admin:accounts_teacher_add')

    def change_view(self, request, object_id, form_url='', extra_context=None):
        return redirect('admin:accounts_teacher_change', pk=object_id)

    @method_decorator(csrf_protect)
    def add_teacher_view(self, request):
        if request.method == 'POST':
            form = TeacherCreationForm(request.POST)
            if form.is_valid():
                user = form.save()
                messages.success(
                    request,
                    f'Teacher "{user.get_full_name_or_username()}" created successfully.'
                )
                return redirect('admin:accounts_teacherprofile_changelist')
        else:
            form = TeacherCreationForm(initial={'employee_id': generate_next_employee_id()})

        context = {
            **self.admin_site.each_context(request),
            'title': 'Add Teacher / Staff',
            'form': form,
            'opts': self.model._meta,
            'has_permission': True,
        }
        return render(request, 'admin/accounts/teacher_form.html', context)

    @method_decorator(csrf_protect)
    def change_teacher_view(self, request, pk):
        profile = get_object_or_404(TeacherProfile, pk=pk)
        user = profile.user
        initial = {
            'first_name': user.first_name,
            'last_name': user.last_name,
            'email': user.email,
            'is_active': user.is_active,
            'employee_id': profile.employee_id,
            'designation': profile.designation,
            'department': profile.department,
            'subjects': profile.subjects,
        }
        if request.method == 'POST':
            form = TeacherChangeForm(request.POST, user_instance=user)
            if form.is_valid():
                form.save(user)
                messages.success(
                    request,
                    f'Teacher "{user.get_full_name_or_username()}" updated successfully.'
                )
                return redirect('admin:accounts_teacherprofile_changelist')
        else:
            form = TeacherChangeForm(initial=initial, user_instance=user)

        context = {
            **self.admin_site.each_context(request),
            'title': f'Edit Teacher – {user.get_full_name_or_username()}',
            'form': form,
            'profile': profile,
            'opts': self.model._meta,
            'has_permission': True,
        }
        return render(request, 'admin/accounts/teacher_form.html', context)

    @admin.display(description='Full Name')
    def full_name_link(self, obj):
        return obj.user.get_full_name_or_username()

    @admin.display(description='Username')
    def username(self, obj):
        return obj.user.username

    @admin.display(description='Email')
    def email(self, obj):
        return obj.user.email

    @admin.display(description='Active', boolean=True)
    def is_active_badge(self, obj):
        return obj.user.is_active
