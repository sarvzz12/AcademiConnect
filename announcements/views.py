from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import Announcement
from accounts.models import User
from notifications.models import Notification
from portal.validators import validate_uploaded_file, ALLOWED_ACADEMIC_EXTENSIONS

@login_required
def announcements_list(request):
    user = request.user
    query = request.GET.get('q', '').strip()
    class_filter = request.GET.get('class', '').strip()

    announcements = Announcement.objects.select_related('author')

    if not user.is_teacher and hasattr(user, 'student_profile'):
        target_class = user.student_profile.class_name
        announcements = announcements.filter(target_class=target_class)

    if query:
        announcements = announcements.filter(
            Q(title__icontains=query) | Q(content__icontains=query)
        )
    if class_filter:
        announcements = announcements.filter(target_class=class_filter)

    announcements = list(announcements)
    if not query and not class_filter:
        available_classes = sorted({a.target_class for a in announcements if a.target_class})
    else:
        available_classes = list(Announcement.objects.values_list('target_class', flat=True).distinct())

    return render(request, 'announcements/list.html', {
        'announcements': announcements,
        'query': query,
        'selected_class': class_filter,
        'available_classes': available_classes,
    })

@login_required
def announcement_create(request):
    if not request.user.is_teacher:
        messages.error(request, "Only teachers can post announcements.")
        return redirect('announcements_list')

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        content = request.POST.get('content', '').strip()
        target_class = request.POST.get('target_class', 'BSc IT - II Year').strip()
        attachment = request.FILES.get('attachment')
        if not title or not content:
            messages.error(request, "Title and content are required.")
            return redirect('announcements_list')
        if attachment:
            is_valid, err = validate_uploaded_file(attachment, ALLOWED_ACADEMIC_EXTENSIONS, max_size_mb=10)
            if not is_valid:
                messages.error(request, err)
                return redirect('announcements_list')

        announcement = Announcement.objects.create(
            title=title,
            content=content,
            author=request.user,
            target_class=target_class,
            attachment=attachment
        )

        # Notify target students
        students = User.objects.filter(is_student=True, student_profile__class_name=target_class)
        for s in students:
            Notification.objects.create(
                user=s,
                title=f"New Announcement: {title}",
                message=f"Posted by {request.user.get_full_name_or_username()}",
                notification_type="announcement",
                link="/announcements/"
            )

        messages.success(request, "Announcement published successfully!")
        return redirect('announcements_list')

    return redirect('announcements_list')

@login_required
def announcement_delete(request, pk):
    if not request.user.is_teacher:
        messages.error(request, "Unauthorized operation.")
        return redirect('announcements_list')

    announcement = get_object_or_404(Announcement, pk=pk)
    if announcement.author == request.user or request.user.is_superuser:
        announcement.delete()
        messages.success(request, "Announcement deleted successfully.")
    else:
        messages.error(request, "You can only delete your own announcements.")

    return redirect('announcements_list')
