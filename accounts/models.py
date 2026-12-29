from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    is_teacher = models.BooleanField(default=False)
    is_student = models.BooleanField(default=False)
    phone = models.CharField(max_length=20, blank=True, null=True)
    department = models.CharField(max_length=100, blank=True, default='Computer Science')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)

    def get_full_name_or_username(self):
        full = self.get_full_name()
        return full if full.strip() else self.username

    def get_role_display(self):
        if self.is_teacher:
            return "Teacher"
        elif self.is_student:
            return "Student"
        return "Administrator"

class TeacherProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='teacher_profile')
    employee_id = models.CharField(max_length=50, unique=True)
    designation = models.CharField(max_length=100, default='Assistant Professor')
    department = models.CharField(max_length=100, default='Computer Science')
    subjects = models.CharField(max_length=255, default='Java Programming, DBMS, Web Development')

    class Meta:
        verbose_name = 'Teacher'
        verbose_name_plural = 'Teachers'

    def __str__(self):
        return f"{self.user.get_full_name_or_username()} ({self.employee_id})"

class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    student_id = models.CharField(max_length=50, unique=True)
    class_name = models.CharField(max_length=100, default='BSc IT - II Year')
    academic_year = models.CharField(max_length=20, default='2025-2026')
    department = models.CharField(max_length=100, default='Computer Science')

    class Meta:
        verbose_name = 'Student'
        verbose_name_plural = 'Students'

    def __str__(self):
        return f"{self.user.get_full_name_or_username()} ({self.student_id})"

