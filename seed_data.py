import os
import sys

# Ensure UTF-8 output encoding for console prints
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

import django
from datetime import timedelta
from django.utils import timezone
from django.core.files.base import ContentFile

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'academiapulse.settings')
django.setup()

from accounts.models import User, TeacherProfile, StudentProfile
from announcements.models import Announcement
from tasks.models import Task, StudentTaskCompletion
from assignments.models import Assignment, AssignmentSubmission
from materials.models import Material
from messaging.models import AcademicGroup, GroupMember, Message
from notifications.models import Notification

def seed():
    print("[+] Seeding AcademiaPulse Database with Group Discussion Data...")

    # 0. Create Admin Superuser (for /admin/ access)
    admin_password = os.environ.get('ADMIN_PASSWORD', 'Admin@123')
    admin_user, admin_created = User.objects.get_or_create(
        username='admin',
        defaults={
            'email': 'admin@example.com',
            'first_name': 'System',
            'last_name': 'Administrator',
            'is_staff': True,
            'is_superuser': True,
            'is_active': True,
            'department': 'Administration',
        }
    )
    reset_admin = os.environ.get('RESET_ADMIN_PASSWORD', '').lower() in ('true', '1', 'yes')
    if admin_created or reset_admin:
        admin_user.set_password(admin_password)
        admin_user.save()
        if reset_admin and not admin_created:
            print("[+] Existing admin password updated from ADMIN_PASSWORD.")

    # 1. Create Teacher
    teacher_user, created = User.objects.get_or_create(
        username='teacher@example.com',
        defaults={
            'email': 'teacher@example.com',
            'first_name': 'Arun',
            'last_name': 'Kumar',
            'is_teacher': True,
            'is_student': False,
            'department': 'Computer Science'
        }
    )
    if created or not teacher_user.check_password('Teacher@123'):
        teacher_user.set_password('Teacher@123')
        teacher_user.save()

    TeacherProfile.objects.get_or_create(
        user=teacher_user,
        defaults={
            'employee_id': 'EMP-CS-401',
            'designation': 'Associate Professor',
            'department': 'Computer Science',
            'subjects': 'Java Programming, DBMS, Web Development'
        }
    )

    # 2. Create Students
    students_info = [
        {'email': 'student@example.com', 'username': 'student@example.com', 'first': 'Saravanan', 'last': 'M', 'sid': '23BIT001'},
        {'email': 'arun@example.com', 'username': 'arun@example.com', 'first': 'Arun', 'last': 'S', 'sid': '23BIT002'},
        {'email': 'priya@example.com', 'username': 'priya@example.com', 'first': 'Priya', 'last': 'R', 'sid': '23BIT003'},
        {'email': 'rahul@example.com', 'username': 'rahul@example.com', 'first': 'Rahul', 'last': 'K', 'sid': '23BIT004'},
    ]

    student_objs = []
    for s_info in students_info:
        stu_user, created = User.objects.get_or_create(
            username=s_info['username'],
            defaults={
                'email': s_info['email'],
                'first_name': s_info['first'],
                'last_name': s_info['last'],
                'is_teacher': False,
                'is_student': True,
                'department': 'Computer Science'
            }
        )
        if created or not stu_user.check_password('Student@123'):
            stu_user.set_password('Student@123')
            stu_user.save()

        StudentProfile.objects.get_or_create(
            user=stu_user,
            defaults={
                'student_id': s_info['sid'],
                'class_name': 'BSc IT - II Year',
                'academic_year': '2025-2026',
                'department': 'Computer Science'
            }
        )
        student_objs.append(stu_user)

    # 3. Create Announcements
    Announcement.objects.get_or_create(
        title='Internal Assessment - II Schedule',
        defaults={
            'content': 'The internal assessment will be conducted next week. Please prepare Units 1-4 thoroughly.',
            'author': teacher_user,
            'target_class': 'BSc IT - II Year',
        }
    )

    # 4. Create Academic Tasks
    t1, _ = Task.objects.get_or_create(
        title='Java Practice Problems Set 1',
        defaults={
            'subject': 'Java Programming',
            'target_class': 'BSc IT - II Year',
            'priority': 'High',
            'deadline': timezone.now() + timedelta(days=3),
            'description': 'Implement Multithreading synchronization and Exception Handling practice programs.',
            'created_by': teacher_user
        }
    )
    StudentTaskCompletion.objects.get_or_create(task=t1, student=student_objs[0], defaults={'is_completed': True, 'completed_at': timezone.now()})

    # 5. Create Assignments & Submissions
    a1, _ = Assignment.objects.get_or_create(
        title='Java Programming - Assignment 02',
        defaults={
            'subject': 'Java Programming',
            'description': 'Implement a Java Swing application for student record storage.',
            'target_class': 'BSc IT - II Year',
            'deadline': timezone.now() + timedelta(days=5),
            'max_marks': 100,
            'created_by': teacher_user
        }
    )

    AssignmentSubmission.objects.get_or_create(
        assignment=a1,
        student=student_objs[0],
        defaults={
            'file': ContentFile(b"Java Assignment 02 Code Submission by Saravanan", name="Java_Assignment_02_Saravanan.pdf"),
            'status': 'Reviewed',
            'marks': 95,
            'feedback': 'Excellent implementation of Swing UI layout!',
            'reviewed_at': timezone.now()
        }
    )

    # 6. Study Materials
    Material.objects.get_or_create(
        title='Java Unit 3 Lecture Notes & Examples',
        defaults={
            'subject': 'Java Programming',
            'description': 'Detailed notes covering Collections Framework and Exception Handling.',
            'target_class': 'BSc IT - II Year',
            'file': ContentFile(b"Java Unit 3 Notes PDF Content", name="Java_Unit3_Notes.pdf"),
            'file_size': '2.4 MB',
            'file_type': 'PDF',
            'uploaded_by': teacher_user
        }
    )

    # 7. Group Academic Chat Setup
    group, _ = AcademicGroup.objects.get_or_create(
        name='BSc IT - II Year Discussion',
        defaults={
            'description': 'Official Class Academic Discussion & Moderated Q&A Room',
            'target_class': 'BSc IT - II Year',
            'teacher': teacher_user
        }
    )

    # Add Members with permissions
    # Saravanan & Arun -> can_chat = True
    # Priya & Rahul -> can_chat = False (View Only)
    GroupMember.objects.get_or_create(group=group, student=student_objs[0], defaults={'can_chat': True})
    GroupMember.objects.get_or_create(group=group, student=student_objs[1], defaults={'can_chat': True})
    GroupMember.objects.get_or_create(group=group, student=student_objs[2], defaults={'can_chat': False})
    GroupMember.objects.get_or_create(group=group, student=student_objs[3], defaults={'can_chat': False})

    # Group Messages
    m1, _ = Message.objects.get_or_create(
        group=group,
        sender=teacher_user,
        content='Tomorrow project review starts at 10 AM. Bring your documentation and code repos.',
    )
    m2, _ = Message.objects.get_or_create(
        group=group,
        sender=student_objs[0],
        content='Okay sir, noted. Our team has prepared the presentation slides.',
    )
    m3, _ = Message.objects.get_or_create(
        group=group,
        sender=student_objs[1],
        content='Sir, should we print hard copies of the system architecture diagram?',
    )

    print("[+] Seeding completed successfully!")

if __name__ == '__main__':
    seed()
