from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
from django.db.models import Count, OuterRef, Q, Subquery
from .models import AcademicGroup, GroupMember, Message
from accounts.models import User, StudentProfile, TeacherProfile
from notifications.models import Notification
from portal.validators import validate_uploaded_file, ALLOWED_CHAT_EXTENSIONS

@login_required
def chat_view(request):
    user = request.user

    # Auto-ensure default group exists for the class if needed
    if user.is_teacher:
        groups = AcademicGroup.objects.filter(teacher=user)
        if not groups.exists():
            group = AcademicGroup.objects.create(
                name='BSc IT - II Year Discussion',
                description='Official Academic Discussion Room for BSc IT II Year students.',
                target_class='BSc IT - II Year',
                teacher=user
            )
            # Add all students to group automatically (default View Only per spec)
            students = User.objects.filter(is_student=True)
            for st in students:
                GroupMember.objects.get_or_create(group=group, student=st, defaults={'can_chat': False})
    elif user.is_student:
        student_profile = getattr(user, 'student_profile', None)
        target_class = student_profile.class_name if student_profile else 'BSc IT - II Year'
        groups = AcademicGroup.objects.filter(target_class=target_class)
        # Ensure student is a member (default View Only)
        for grp in groups:
            GroupMember.objects.get_or_create(group=grp, student=user, defaults={'can_chat': False})

    return render(request, 'messaging/chat.html', {
        'user_is_teacher': user.is_teacher
    })

@login_required
@require_GET
def api_groups_list(request):
    user = request.user
    groups_data = []

    if user.is_teacher:
        groups = list(
            AcademicGroup.objects.filter(teacher=user)
            .select_related('teacher')
            .annotate(student_count=Count('members'))
        )
        can_chat_map = {g.id: True for g in groups}
    elif user.is_superuser:
        groups = list(
            AcademicGroup.objects.select_related('teacher')
            .annotate(student_count=Count('members'))
        )
        can_chat_map = {g.id: True for g in groups}
    else:
        memberships = list(
            GroupMember.objects.filter(student=user).values_list('group_id', 'can_chat')
        )
        can_chat_map = {gid: allowed for gid, allowed in memberships}
        groups = list(
            AcademicGroup.objects.filter(id__in=can_chat_map.keys())
            .select_related('teacher')
            .annotate(student_count=Count('members'))
        )

    last_msg_map = {}
    if groups:
        latest_ids = (
            Message.objects.filter(group_id=OuterRef('group_id'))
            .order_by('-created_at', '-id')
            .values('id')[:1]
        )
        for m in Message.objects.filter(group__in=groups, id=Subquery(latest_ids)):
            last_msg_map[m.group_id] = m
    for g in groups:
        last_msg = last_msg_map.get(g.id)
        if last_msg:
            last_text = last_msg.content if last_msg.content else ('Attached File' if last_msg.attachment else 'No messages yet')
        else:
            last_text = 'No messages yet'

        groups_data.append({
            'group_id': g.id,
            'name': g.name,
            'description': g.description,
            'teacher_name': g.teacher.get_full_name_or_username(),
            'student_count': g.student_count,
            'last_message': last_text,
            'last_time': last_msg.created_at.strftime('%H:%M') if last_msg else '',
            'user_can_chat': can_chat_map.get(g.id, False),
        })

    return JsonResponse({'success': True, 'groups': groups_data})

@login_required
@require_GET
def api_group_thread(request, group_id):
    user = request.user
    group = get_object_or_404(AcademicGroup.objects.select_related('teacher'), id=group_id)

    # Authorization Check: Must be Teacher, Superuser, or GroupMember
    if user.is_teacher or user.is_superuser:
        if group.teacher != user and not user.is_superuser:
            mem = GroupMember.objects.filter(group=group, student=user).first()
            if not mem:
                return JsonResponse({'success': False, 'error': 'Forbidden group access.'}, status=403)
            can_chat = mem.can_chat
        else:
            can_chat = True
    else:
        mem = GroupMember.objects.filter(group=group, student=user).first()
        if not mem:
            student_profile = getattr(user, 'student_profile', None)
            if user.is_student and (not student_profile or student_profile.class_name == group.target_class):
                mem = GroupMember.objects.create(group=group, student=user, can_chat=False)
            else:
                return JsonResponse({'success': False, 'error': 'Forbidden group access.'}, status=403)
        can_chat = mem.can_chat

    messages_qs = group.messages.select_related('sender').all()
    messages_data = []

    for msg in messages_qs:
        sender_role = 'TEACHER' if msg.sender.is_teacher else 'STUDENT'
        messages_data.append({
            'id': msg.id,
            'sender_id': msg.sender_id,
            'sender_name': msg.sender.get_full_name_or_username(),
            'sender_role': sender_role,
            'is_me': msg.sender_id == user.id,
            'content': msg.content,
            'attachment_url': msg.attachment.url if msg.attachment else '',
            'attachment_name': msg.attachment.name.split('/')[-1] if msg.attachment else '',
            'time': msg.created_at.strftime('%b %d, %I:%M %p')
        })

    # Members list for Teacher management
    members_data = []
    if user.is_teacher:
        members_qs = group.members.select_related('student', 'student__student_profile')
        for m in members_qs:
            student_profile = getattr(m.student, 'student_profile', None)
            members_data.append({
                'student_id': m.student.id,
                'name': m.student.get_full_name_or_username(),
                'sid': student_profile.student_id if student_profile else 'STU',
                'can_chat': m.can_chat
            })

    return JsonResponse({
        'success': True,
        'group': {
            'id': group.id,
            'name': group.name,
            'teacher_name': group.teacher.get_full_name_or_username(),
            'student_count': group.members.count(),
            'description': group.description,
        },
        'user_can_chat': can_chat,
        'messages': messages_data,
        'members': members_data
    })

@login_required
@require_POST
def api_send_group_message(request):
    user = request.user
    group_id = request.POST.get('group_id')
    content = request.POST.get('content', '').strip()
    attachment = request.FILES.get('attachment')

    if not content and not attachment:
        return JsonResponse({'success': False, 'error': 'Message content or attachment required.'}, status=400)

    if attachment:
        is_valid, err = validate_uploaded_file(attachment, ALLOWED_CHAT_EXTENSIONS, max_size_mb=5)
        if not is_valid:
            return JsonResponse({'success': False, 'error': err}, status=400)

    group = get_object_or_404(AcademicGroup, id=group_id)

    # STRICT BACKEND AUTHORIZATION CHECK
    if user.is_teacher or user.is_superuser:
        if group.teacher != user and not user.is_superuser:
            return JsonResponse({'success': False, 'error': 'Unauthorized group.'}, status=403)
    else:
        # Check student membership and can_chat permission in DB
        member = GroupMember.objects.filter(group=group, student=user).first()
        if not member or not member.can_chat:
            return JsonResponse({
                'success': False,
                'error': '🔒 You have view-only access. Your teacher has disabled messaging in this discussion group.'
            }, status=403)

    msg = Message.objects.create(
        group=group,
        sender=user,
        content=content,
        attachment=attachment
    )

    # Notify group members (optional summary notification)
    return JsonResponse({
        'success': True,
        'message': {
            'id': msg.id,
            'sender_id': msg.sender_id,
            'sender_name': user.get_full_name_or_username(),
            'sender_role': 'TEACHER' if user.is_teacher else 'STUDENT',
            'is_me': True,
            'content': msg.content,
            'attachment_url': msg.attachment.url if msg.attachment else '',
            'attachment_name': msg.attachment.name.split('/')[-1] if msg.attachment else '',
            'time': msg.created_at.strftime('%b %d, %I:%M %p')
        }
    })

@login_required
@require_POST
def api_toggle_group_permission(request):
    if not request.user.is_teacher:
        return JsonResponse({'success': False, 'error': 'Unauthorized. Teachers only.'}, status=403)

    group_id = request.POST.get('group_id')
    student_id = request.POST.get('student_id')
    can_chat = request.POST.get('can_chat') == 'true'

    group = get_object_or_404(AcademicGroup, id=group_id, teacher=request.user)
    student = get_object_or_404(User, id=student_id, is_student=True)

    member, created = GroupMember.objects.get_or_create(group=group, student=student)
    member.can_chat = can_chat
    member.save()

    # Notify student
    status_text = "enabled" if can_chat else "disabled (view-only)"
    Notification.objects.create(
        user=student,
        title="Class Discussion Permission Updated",
        message=f"Prof. {request.user.get_full_name_or_username()} has {status_text} your chat permission in {group.name}.",
        notification_type="message",
        link="/messages/"
    )

    return JsonResponse({'success': True, 'can_chat': member.can_chat})
