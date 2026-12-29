from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from .models import User, TeacherProfile, StudentProfile
from portal.validators import validate_uploaded_file, ALLOWED_IMAGE_EXTENSIONS

@never_cache
@ensure_csrf_cookie
def login_view(request):
    if request.method == 'GET' and request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        identifier = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        remember_me = request.POST.get('remember_me')

        user = None
        if identifier and password:
            matched_user = (
                User.objects.filter(email__iexact=identifier).first()
            )
            if not matched_user:
                stu_profile = (
                    StudentProfile.objects.select_related('user')
                    .filter(student_id__iexact=identifier)
                    .first()
                )
                if stu_profile:
                    matched_user = stu_profile.user
            if not matched_user:
                tea_profile = (
                    TeacherProfile.objects.select_related('user')
                    .filter(employee_id__iexact=identifier)
                    .first()
                )
                if tea_profile:
                    matched_user = tea_profile.user

            if matched_user:
                user = authenticate(request, username=matched_user.username, password=password)

        if user is not None:
            login(request, user)
            if not remember_me:
                request.session.set_expiry(0)
            messages.success(request, f"Welcome back, {user.get_full_name_or_username()}!")
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid email / ID or password. Please try again.")

    return render(request, 'accounts/login.html')

@never_cache
def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out successfully.")
    return redirect('login')

@login_required
def profile_view(request):
    user = request.user
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        department = request.POST.get('department', '').strip()

        if email and User.objects.filter(email__iexact=email).exclude(pk=user.pk).exists():
            messages.error(request, "That email address is already used by another account.")
            return redirect('profile')

        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        user.phone = phone
        user.department = department
        
        if 'avatar' in request.FILES:
            avatar_file = request.FILES['avatar']
            is_valid, err = validate_uploaded_file(avatar_file, ALLOWED_IMAGE_EXTENSIONS, max_size_mb=5)
            if not is_valid:
                messages.error(request, err)
                return redirect('profile')
            user.avatar = avatar_file

        user.save()

        if user.is_teacher and hasattr(user, 'teacher_profile'):
            profile = user.teacher_profile
            profile.designation = request.POST.get('designation', profile.designation)
            profile.subjects = request.POST.get('subjects', profile.subjects)
            profile.save()
        elif user.is_student and hasattr(user, 'student_profile'):
            profile = user.student_profile
            profile.class_name = request.POST.get('class_name', profile.class_name)
            profile.academic_year = request.POST.get('academic_year', profile.academic_year)
            profile.save()

        messages.success(request, "Your profile has been updated successfully.")
        return redirect('profile')

    return render(request, 'profile/view.html', {'user_obj': user})
