from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import Material
from accounts.models import User
from notifications.models import Notification
from portal.validators import validate_uploaded_file, ALLOWED_ACADEMIC_EXTENSIONS

@login_required
def materials_list(request):
    user = request.user
    query = request.GET.get('q', '').strip()
    subject_filter = request.GET.get('subject', '').strip()
    file_type_filter = request.GET.get('file_type', '').strip()

    materials = Material.objects.select_related('uploaded_by')

    if not user.is_teacher and hasattr(user, 'student_profile'):
        target_class = user.student_profile.class_name
        materials = materials.filter(target_class=target_class)

    if query:
        materials = materials.filter(Q(title__icontains=query) | Q(subject__icontains=query) | Q(description__icontains=query))
    if subject_filter:
        materials = materials.filter(subject=subject_filter)
    if file_type_filter:
        materials = materials.filter(file_type__iexact=file_type_filter)

    materials = list(materials)
    if not query and not subject_filter and not file_type_filter:
        available_subjects = sorted({m.subject for m in materials if m.subject})
        available_file_types = sorted({m.file_type for m in materials if m.file_type})
    else:
        facets = list(Material.objects.values_list('subject', 'file_type').distinct())
        available_subjects = sorted({s for s, _ in facets if s})
        available_file_types = sorted({ft for _, ft in facets if ft})

    return render(request, 'materials/list.html', {
        'materials': materials,
        'query': query,
        'selected_subject': subject_filter,
        'selected_file_type': file_type_filter,
        'available_subjects': available_subjects,
        'available_file_types': available_file_types,
    })

@login_required
def material_upload(request):
    if not request.user.is_teacher:
        messages.error(request, "Only teachers can upload study materials.")
        return redirect('materials_list')

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        subject = request.POST.get('subject', '').strip()
        description = request.POST.get('description', '').strip()
        target_class = request.POST.get('target_class', 'BSc IT - II Year').strip()
        material_file = request.FILES.get('material_file')

        if not material_file:
            messages.error(request, "Please attach a file.")
            return redirect('materials_list')
        is_valid, err = validate_uploaded_file(material_file, ALLOWED_ACADEMIC_EXTENSIONS, max_size_mb=20)
        if not is_valid:
            messages.error(request, err)
            return redirect('materials_list')

        # Determine file type and formatted file size
        file_ext = material_file.name.split('.')[-1].upper() if '.' in material_file.name else 'FILE'
        size_bytes = material_file.size
        if size_bytes > 1024 * 1024:
            formatted_size = f"{round(size_bytes / (1024 * 1024), 1)} MB"
        else:
            formatted_size = f"{round(size_bytes / 1024, 1)} KB"

        material = Material.objects.create(
            title=title,
            subject=subject,
            description=description,
            target_class=target_class,
            file=material_file,
            file_size=formatted_size,
            file_type=file_ext,
            uploaded_by=request.user
        )

        # Notify target students
        students = User.objects.filter(is_student=True, student_profile__class_name=target_class)
        for s in students:
            Notification.objects.create(
                user=s,
                title=f"New Study Material: {title}",
                message=f"Subject: {subject} ({file_ext})",
                notification_type="material",
                link="/materials/"
            )

        messages.success(request, "Study material uploaded successfully!")
        return redirect('materials_list')

    return redirect('materials_list')

@login_required
def material_delete(request, pk):
    if not request.user.is_teacher:
        messages.error(request, "Unauthorized operation.")
        return redirect('materials_list')

    material = get_object_or_404(Material, pk=pk)
    if material.uploaded_by == request.user or request.user.is_superuser:
        material.delete()
        messages.success(request, "Study material deleted successfully.")
    else:
        messages.error(request, "You can only delete materials uploaded by you.")

    return redirect('materials_list')
