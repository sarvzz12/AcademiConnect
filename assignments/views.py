from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.db.models import Count, Q
from .models import Assignment, AssignmentSubmission
from accounts.models import User
from notifications.models import Notification
from portal.validators import validate_uploaded_file, ALLOWED_ACADEMIC_EXTENSIONS

@login_required
def assignments_list(request):
    user = request.user
    query = request.GET.get('q', '').strip()
    subject_filter = request.GET.get('subject', '').strip()

    if user.is_teacher:
        assignments = Assignment.objects.filter(created_by=user)
    else:
        student_profile = getattr(user, 'student_profile', None)
        target_class = student_profile.class_name if student_profile else 'BSc IT - II Year'
        assignments = Assignment.objects.filter(target_class=target_class)

    if query:
        assignments = assignments.filter(Q(title__icontains=query) | Q(subject__icontains=query) | Q(description__icontains=query))
    if subject_filter:
        assignments = assignments.filter(subject=subject_filter)

    total_students = User.objects.filter(is_student=True).count() if user.is_teacher else 0

    assignments_data = []
    now = timezone.now()

    if user.is_teacher:
        assignments = list(
            assignments.select_related('created_by').annotate(
                submitted_count=Count('submissions', distinct=True),
                reviewed_count=Count('submissions', filter=Q(submissions__status='Reviewed'), distinct=True),
            )
        )
        available_subjects = (
            sorted({a.subject for a in assignments if a.subject})
            if not query and not subject_filter
            else list(Assignment.objects.values_list('subject', flat=True).distinct())
        )
        for ass in assignments:
            assignments_data.append({
                'assignment': ass,
                'submitted_count': ass.submitted_count,
                'reviewed_count': ass.reviewed_count,
                'total_students': total_students,
                'is_expired': ass.deadline < now,
            })
    else:
        assignments = list(assignments.select_related('created_by'))
        available_subjects = (
            sorted({a.subject for a in assignments if a.subject})
            if not query and not subject_filter
            else list(Assignment.objects.values_list('subject', flat=True).distinct())
        )
        submission_map = {
            sub.assignment_id: sub
            for sub in AssignmentSubmission.objects.filter(assignment__in=assignments, student=user)
        }
        for ass in assignments:
            submission = submission_map.get(ass.id)
            assignments_data.append({
                'assignment': ass,
                'is_submitted': submission is not None,
                'submission': submission,
                'is_expired': ass.deadline < now,
            })

    return render(request, 'assignments/list.html', {
        'assignments_data': assignments_data,
        'query': query,
        'selected_subject': subject_filter,
        'available_subjects': available_subjects,
    })

@login_required
def assignment_create(request):
    if not request.user.is_teacher:
        messages.error(request, "Only teachers can create assignments.")
        return redirect('assignments_list')

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        subject = request.POST.get('subject', '').strip()
        description = request.POST.get('description', '').strip()
        target_class = request.POST.get('target_class', 'BSc IT - II Year').strip()
        deadline = request.POST.get('deadline')
        try:
            max_marks = int(request.POST.get('max_marks', 100))
            if max_marks <= 0:
                raise ValueError
        except (TypeError, ValueError):
            messages.error(request, "Maximum marks must be a positive number.")
            return redirect('assignments_list')
        attachment = request.FILES.get('attachment')
        if not title or not deadline:
            messages.error(request, "Assignment title and deadline are required.")
            return redirect('assignments_list')
        if attachment:
            is_valid, err = validate_uploaded_file(attachment, ALLOWED_ACADEMIC_EXTENSIONS, max_size_mb=10)
            if not is_valid:
                messages.error(request, err)
                return redirect('assignments_list')

        assignment = Assignment.objects.create(
            title=title,
            subject=subject,
            description=description,
            target_class=target_class,
            deadline=deadline,
            max_marks=max_marks,
            attachment=attachment,
            created_by=request.user
        )

        # Notify target students
        students = User.objects.filter(is_student=True, student_profile__class_name=target_class)
        for s in students:
            Notification.objects.create(
                user=s,
                title=f"New Assignment: {title}",
                message=f"Subject: {subject} | Deadline: {deadline}",
                notification_type="assignment",
                link="/assignments/"
            )

        messages.success(request, "Assignment published successfully!")
        return redirect('assignments_list')

    return redirect('assignments_list')

@login_required
def assignment_submit(request, pk):
    if not request.user.is_student:
        messages.error(request, "Only students can submit assignments.")
        return redirect('assignments_list')

    assignment = get_object_or_404(Assignment, pk=pk)

    if request.method == 'POST':
        submission_file = request.FILES.get('submission_file')
        if not submission_file:
            messages.error(request, "Please attach a valid file for submission.")
            return redirect('assignments_list')
        is_valid, err = validate_uploaded_file(submission_file, ALLOWED_ACADEMIC_EXTENSIONS, max_size_mb=15)
        if not is_valid:
            messages.error(request, err)
            return redirect('assignments_list')

        # Check existing submission
        existing = AssignmentSubmission.objects.filter(assignment=assignment, student=request.user).first()
        if existing:
            existing.file = submission_file
            existing.submitted_at = timezone.now()
            existing.status = 'Submitted'
            existing.save()
            messages.success(request, "Assignment resubmitted successfully!")
        else:
            AssignmentSubmission.objects.create(
                assignment=assignment,
                student=request.user,
                file=submission_file,
                status='Submitted'
            )
            messages.success(request, "Assignment submitted successfully!")

        # Notify teacher
        Notification.objects.create(
            user=assignment.created_by,
            title="New Assignment Submission",
            message=f"{request.user.get_full_name_or_username()} submitted {assignment.title}",
            notification_type="submission",
            link="/submissions/"
        )

        return redirect('assignments_list')

    return redirect('assignments_list')

@login_required
def submissions_manage(request):
    if not request.user.is_teacher:
        return redirect('dashboard')

    assignment_id = request.GET.get('assignment_id')
    status_filter = request.GET.get('status', '').strip()
    query = request.GET.get('q', '').strip()

    assignments = Assignment.objects.filter(created_by=request.user)
    selected_assignment = None
    if assignment_id:
        selected_assignment = get_object_or_404(Assignment, pk=assignment_id, created_by=request.user)

    all_students = User.objects.filter(is_student=True).select_related('student_profile')
    if query:
        all_students = all_students.filter(
            Q(first_name__icontains=query) | Q(last_name__icontains=query) | Q(username__icontains=query)
        )

    # Submissions lookup dict
    submission_query = AssignmentSubmission.objects.filter(assignment__created_by=request.user)
    if selected_assignment:
        submission_query = submission_query.filter(assignment=selected_assignment)

    submission_dict = {sub.student_id: sub for sub in submission_query}

    students_table = []
    for st in all_students:
        sub = submission_dict.get(st.id)
        sub_status = sub.status if sub else 'Pending'

        if status_filter:
            if status_filter == 'Submitted' and (not sub or sub.status != 'Submitted'):
                continue
            elif status_filter == 'Pending' and sub:
                continue
            elif status_filter == 'Reviewed' and (not sub or sub.status != 'Reviewed'):
                continue

        students_table.append({
            'student': st,
            'submission': sub,
            'status': sub_status,
        })

    context = {
        'assignments': assignments,
        'selected_assignment': selected_assignment,
        'students_table': students_table,
        'selected_status': status_filter,
        'query': query,
        'total_count': len(all_students),
        'submitted_count': len([s for s in students_table if s['submission']]),
        'pending_count': len([s for s in students_table if not s['submission']]),
    }
    return render(request, 'assignments/submissions_manage.html', context)

@login_required
@require_POST
def api_grade_submission(request, pk):
    if not request.user.is_teacher:
        return JsonResponse({'success': False, 'error': 'Unauthorized'}, status=403)

    submission = get_object_or_404(AssignmentSubmission, pk=pk, assignment__created_by=request.user)
    marks = request.POST.get('marks')
    feedback = request.POST.get('feedback', '').strip()

    if marks is not None and marks != '':
        try:
            parsed_marks = int(marks)
        except ValueError:
            return JsonResponse({'success': False, 'error': 'Marks must be a valid integer.'}, status=400)
        if parsed_marks < 0 or parsed_marks > submission.assignment.max_marks:
            return JsonResponse({'success': False, 'error': f'Marks must be between 0 and {submission.assignment.max_marks}.'}, status=400)
        submission.marks = parsed_marks
    
    submission.feedback = feedback
    submission.status = 'Reviewed'
    submission.reviewed_at = timezone.now()
    submission.save()

    # Notify student
    Notification.objects.create(
        user=submission.student,
        title="Assignment Reviewed",
        message=f"Prof. {request.user.get_full_name_or_username()} graded {submission.assignment.title}: {submission.marks}/{submission.assignment.max_marks}",
        notification_type="feedback",
        link="/assignments/"
    )

    return JsonResponse({
        'success': True,
        'marks': submission.marks,
        'feedback': submission.feedback,
        'status': submission.status
    })
