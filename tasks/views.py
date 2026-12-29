from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.db.models import Count, Q
from .models import Task, StudentTaskCompletion
from accounts.models import User
from notifications.models import Notification
from portal.validators import validate_uploaded_file, ALLOWED_ACADEMIC_EXTENSIONS

@login_required
def tasks_list(request):
    user = request.user
    query = request.GET.get('q', '').strip()
    priority_filter = request.GET.get('priority', '').strip()
    status_filter = request.GET.get('status', '').strip()

    if user.is_teacher:
        tasks = Task.objects.filter(created_by=user)
    else:
        student_profile = getattr(user, 'student_profile', None)
        target_class = student_profile.class_name if student_profile else 'BSc IT - II Year'
        tasks = Task.objects.filter(target_class=target_class)

    if query:
        tasks = tasks.filter(Q(title__icontains=query) | Q(subject__icontains=query) | Q(description__icontains=query))
    if priority_filter:
        tasks = tasks.filter(priority=priority_filter)

    total_students = User.objects.filter(is_student=True).count() if user.is_teacher else 0

    tasks_data = []
    now = timezone.now()

    if user.is_teacher:
        tasks = list(
            tasks.select_related('created_by').annotate(
                completed_count=Count('completions', filter=Q(completions__is_completed=True))
            )
        )
        for task in tasks:
            tasks_data.append({
                'task': task,
                'completed_count': task.completed_count,
                'total_students': total_students,
                'is_overdue': task.deadline < now,
            })
    else:
        tasks = list(tasks.select_related('created_by'))
        completion_map = {
            c.task_id: c.is_completed
            for c in StudentTaskCompletion.objects.filter(task__in=tasks, student=user)
        }
        for task in tasks:
            is_completed = completion_map.get(task.id, False)
            is_overdue = task.deadline < now and not is_completed

            if is_completed:
                task_status = "Completed"
            elif is_overdue:
                task_status = "Overdue"
            else:
                task_status = "Pending"

            if status_filter and task_status.lower() != status_filter.lower():
                continue

            tasks_data.append({
                'task': task,
                'is_completed': is_completed,
                'task_status': task_status,
                'is_overdue': is_overdue,
            })

    return render(request, 'tasks/list.html', {
        'tasks_data': tasks_data,
        'query': query,
        'selected_priority': priority_filter,
        'selected_status': status_filter,
    })

@login_required
def task_create(request):
    if not request.user.is_teacher:
        messages.error(request, "Only teachers can create tasks.")
        return redirect('tasks_list')

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        subject = request.POST.get('subject', '').strip()
        description = request.POST.get('description', '').strip()
        target_class = request.POST.get('target_class', 'BSc IT - II Year').strip()
        priority = request.POST.get('priority', 'Medium')
        deadline = request.POST.get('deadline')
        attachment = request.FILES.get('attachment')
        if not title or not deadline:
            messages.error(request, "Task title and deadline are required.")
            return redirect('tasks_list')
        if attachment:
            is_valid, err = validate_uploaded_file(attachment, ALLOWED_ACADEMIC_EXTENSIONS, max_size_mb=10)
            if not is_valid:
                messages.error(request, err)
                return redirect('tasks_list')

        task = Task.objects.create(
            title=title,
            subject=subject,
            description=description,
            target_class=target_class,
            priority=priority,
            deadline=deadline,
            attachment=attachment,
            created_by=request.user
        )

        # Notify target students
        students = User.objects.filter(is_student=True, student_profile__class_name=target_class)
        for s in students:
            Notification.objects.create(
                user=s,
                title=f"New Task Assigned: {title}",
                message=f"Subject: {subject} | Due: {deadline}",
                notification_type="task",
                link="/tasks/"
            )

        messages.success(request, "Academic task created successfully!")
        return redirect('tasks_list')

    return redirect('tasks_list')

@login_required
def task_delete(request, pk):
    if not request.user.is_teacher:
        messages.error(request, "Unauthorized operation.")
        return redirect('tasks_list')

    task = get_object_or_404(Task, pk=pk)
    if task.created_by == request.user or request.user.is_superuser:
        task.delete()
        messages.success(request, "Task deleted successfully.")
    else:
        messages.error(request, "You can only delete your own tasks.")

    return redirect('tasks_list')

@login_required
@require_POST
def api_toggle_task_completion(request, pk):
    if not request.user.is_student:
        return JsonResponse({'success': False, 'error': 'Only students can mark tasks'}, status=403)

    task = get_object_or_404(Task, pk=pk)
    completion, created = StudentTaskCompletion.objects.get_or_create(
        task=task, student=request.user
    )
    completion.is_completed = not completion.is_completed
    completion.completed_at = timezone.now() if completion.is_completed else None
    completion.save()

    return JsonResponse({
        'success': True,
        'is_completed': completion.is_completed,
        'status_display': 'Completed' if completion.is_completed else ('Overdue' if task.deadline < timezone.now() else 'Pending')
    })
