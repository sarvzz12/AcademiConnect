from django.http import HttpResponse
from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect

from accounts import views as accounts_views
from portal import views as portal_views
from announcements import views as announcements_views
from tasks import views as tasks_views
from assignments import views as assignments_views
from materials import views as materials_views
from messaging import views as messaging_views
from notifications import views as notifications_views

urlpatterns = [
    path('favicon.ico', lambda req: HttpResponse(status=204)),
    path('admin/', admin.site.urls),
    path('', lambda req: redirect('dashboard')),

    # Auth & Profile
    path('accounts/login/', accounts_views.login_view, name='login'),
    path('accounts/logout/', accounts_views.logout_view, name='logout'),
    path('profile/', accounts_views.profile_view, name='profile'),

    # Portal / Dashboard / Students
    path('dashboard/', portal_views.dashboard_view, name='dashboard'),
    path('students/', portal_views.students_list_view, name='students_list'),
    path('api/chat-access/toggle/', portal_views.api_toggle_chat_access, name='api_toggle_chat_access'),

    # Announcements
    path('announcements/', announcements_views.announcements_list, name='announcements_list'),
    path('announcements/create/', announcements_views.announcement_create, name='announcement_create'),
    path('announcements/<int:pk>/delete/', announcements_views.announcement_delete, name='announcement_delete'),

    # Tasks
    path('tasks/', tasks_views.tasks_list, name='tasks_list'),
    path('tasks/create/', tasks_views.task_create, name='task_create'),
    path('tasks/<int:pk>/delete/', tasks_views.task_delete, name='task_delete'),
    path('api/tasks/<int:pk>/toggle/', tasks_views.api_toggle_task_completion, name='api_toggle_task_completion'),

    # Assignments & Submissions
    path('assignments/', assignments_views.assignments_list, name='assignments_list'),
    path('assignments/create/', assignments_views.assignment_create, name='assignment_create'),
    path('assignments/<int:pk>/submit/', assignments_views.assignment_submit, name='assignment_submit'),
    path('submissions/', assignments_views.submissions_manage, name='submissions_manage'),
    path('api/submissions/<int:pk>/grade/', assignments_views.api_grade_submission, name='api_grade_submission'),

    # Materials
    path('materials/', materials_views.materials_list, name='materials_list'),
    path('materials/upload/', materials_views.material_upload, name='material_upload'),
    path('materials/<int:pk>/delete/', materials_views.material_delete, name='material_delete'),

    # Group Academic Chat / Class Discussions
    path('messages/', messaging_views.chat_view, name='chat_view'),
    path('api/messages/groups/', messaging_views.api_groups_list, name='api_groups_list'),
    path('api/messages/group/<int:group_id>/', messaging_views.api_group_thread, name='api_group_thread'),
    path('api/messages/send/', messaging_views.api_send_group_message, name='api_send_group_message'),
    path('api/messages/permission/toggle/', messaging_views.api_toggle_group_permission, name='api_toggle_group_permission'),

    # Notifications
    path('notifications/', notifications_views.notifications_list, name='notifications_list'),
    path('api/notifications/<int:pk>/read/', notifications_views.api_mark_notification_read, name='api_mark_notification_read'),
    path('api/notifications/read-all/', notifications_views.api_mark_all_read, name='api_mark_all_read'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
