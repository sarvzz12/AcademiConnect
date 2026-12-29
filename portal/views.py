from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Count
from django.views.decorators.http import require_POST


def csrf_failure_view(request, reason=''):
    """Handle stale CSRF tokens gracefully (e.g. login tab left open across tabs)."""
    if request.path.startswith('/api/'):
        return JsonResponse(
            {'success': False, 'error': 'Session security token expired. Please refresh and try again.'},
            status=403,
        )
    if request.path in ('/accounts/login/', '/admin/login/'):
        messages.warning(request, 'Your login page expired after another session change. Please sign in again.')
        return redirect(request.path)
    return render(
        request,
        'errors/csrf_failure.html',
        {'reason': reason},
        status=403,
    )

from accounts.models import User, StudentProfile, TeacherProfile
from announcements.models import Announcement
from tasks.models import Task, StudentTaskCompletion
from assignments.models import Assignment, AssignmentSubmission
from materials.models import Material
from messaging.models import AcademicGroup, GroupMember
from notifications.models import Notification

@login_required
def dashboard_view(request):
    user = request.user
    if user.is_teacher:
        return teacher_dashboard(request)
    else:
        return student_dashboard(request)

def teacher_dashboard(request):
    user = request.user
    active_tasks = Task.objects.filter(created_by=user).count()
    active_assignments = Assignment.objects.filter(created_by=user).count()
    pending_submissions = AssignmentSubmission.objects.filter(
        assignment__created_by=user, status='Submitted'
    ).count()
    total_students = User.objects.filter(is_student=True).count()

    recent_announcements = list(Announcement.objects.filter(author=user).select_related('author')[:4])

    # Upcoming deadlines with submission counts (single annotated query)
    assignments = list(
        Assignment.objects.filter(created_by=user)
        .annotate(submitted_count=Count('submissions'))
        .order_by('deadline')[:5]
    )
    upcoming_deadlines = []
    for ass in assignments:
        submitted_count = ass.submitted_count
        progress_pct = int((submitted_count / total_students) * 100) if total_students > 0 else 0
        upcoming_deadlines.append({
            'assignment': ass,
            'submitted_count': submitted_count,
            'total_students': total_students,
            'progress_pct': progress_pct
        })

    # Recent activity stream
    recent_submissions = AssignmentSubmission.objects.filter(
        assignment__created_by=user
    ).select_related('student', 'assignment')[:5]

    context = {
        'active_tasks_count': active_tasks,
        'active_assignments_count': active_assignments,
        'pending_submissions_count': pending_submissions,
        'total_students_count': total_students,
        'recent_announcements': recent_announcements,
        'upcoming_deadlines': upcoming_deadlines,
        'recent_submissions': recent_submissions,
    }
    return render(request, 'dashboard/teacher_dashboard.html', context)

def student_dashboard(request):
    user = request.user
    student_profile = getattr(user, 'student_profile', None)
    target_class = student_profile.class_name if student_profile else 'BSc IT - II Year'

    # Pending tasks for this student
    all_tasks = Task.objects.filter(target_class=target_class)
    completed_task_ids = StudentTaskCompletion.objects.filter(
        student=user, is_completed=True
    ).values_list('task_id', flat=True)
    pending_tasks_count = all_tasks.exclude(id__in=completed_task_ids).count()

    # Submitted assignments lookup (single query)
    submitted_map = {
        sub.assignment_id: sub
        for sub in AssignmentSubmission.objects.filter(student=user)
    }
    all_assignments = Assignment.objects.filter(target_class=target_class)
    pending_assignments_count = all_assignments.exclude(id__in=submitted_map.keys()).count()

    new_announcements_count = Announcement.objects.filter(target_class=target_class).count()
    available_materials_count = Material.objects.filter(target_class=target_class).count()

    # Upcoming deadlines
    upcoming_assignments = []
    for ass in all_assignments.order_by('deadline')[:4]:
        submission = submitted_map.get(ass.id)
        upcoming_assignments.append({
            'assignment': ass,
            'is_submitted': submission is not None,
            'submission': submission,
        })

    recent_announcements = Announcement.objects.filter(target_class=target_class).select_related('author')[:3]
    recent_materials = Material.objects.filter(target_class=target_class).select_related('uploaded_by')[:4]

    context = {
        'pending_tasks_count': pending_tasks_count,
        'pending_assignments_count': pending_assignments_count,
        'new_announcements_count': new_announcements_count,
        'available_materials_count': available_materials_count,
        'upcoming_assignments': upcoming_assignments,
        'recent_announcements': recent_announcements,
        'recent_materials': recent_materials,
    }
    return render(request, 'dashboard/student_dashboard.html', context)

@login_required
def students_list_view(request):
    if not request.user.is_teacher:
        return redirect('dashboard')

    query = request.GET.get('q', '').strip()
    students = User.objects.filter(is_student=True).select_related('student_profile')
    if query:
        students = students.filter(
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(username__icontains=query) |
            Q(student_profile__student_id__icontains=query)
        )

    # Get teacher's main group
    group = AcademicGroup.objects.filter(teacher=request.user).first()
    access_dict = {}
    if group:
        members = GroupMember.objects.filter(group=group)
        for m in members:
            access_dict[m.student_id] = m.can_chat

    student_data = []
    for s in students:
        has_access = access_dict.get(s.id, False)
        student_data.append({
            'student': s,
            'profile': getattr(s, 'student_profile', None),
            'has_chat_access': has_access,
        })

    return render(request, 'students/list.html', {'students': student_data, 'query': query})

@login_required
@require_POST
def api_toggle_chat_access(request):
    if not request.user.is_teacher:
        return JsonResponse({'success': False, 'error': 'Unauthorized'}, status=403)

    student_id = request.POST.get('student_id')
    is_allowed = request.POST.get('is_allowed') == 'true'

    student = get_object_or_404(User, id=student_id, is_student=True)
    group, _ = AcademicGroup.objects.get_or_create(
        teacher=request.user,
        defaults={'name': 'BSc IT - II Year Discussion', 'target_class': 'BSc IT - II Year'}
    )

    member, created = GroupMember.objects.get_or_create(group=group, student=student)
    member.can_chat = is_allowed
    member.save()

    # Create notification for student
    status_msg = "enabled" if is_allowed else "disabled (view-only)"
    Notification.objects.create(
        user=student,
        title="Class Discussion Permission Updated",
        message=f"Prof. {request.user.get_full_name_or_username()} has {status_msg} your messaging permission in {group.name}.",
        notification_type="message",
        link="/messages/"
    )

    return JsonResponse({'success': True, 'is_allowed': member.can_chat})
