from django.contrib import admin
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import StudentProfile, TeacherProfile, User
from messaging.models import AcademicGroup, GroupMember, Message
from portal.validators import (
    ALLOWED_ACADEMIC_EXTENSIONS,
    ALLOWED_CHAT_EXTENSIONS,
    validate_uploaded_file,
)


class AdminAccountWorkflowTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            username='superadmin',
            email='superadmin@example.com',
            password='AdminPassword123!',
        )
        self.client = Client(enforce_csrf_checks=True)
        self.client.force_login(self.admin_user)

    def _get_csrf(self, url):
        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)
        token = res.cookies.get('csrftoken')
        return token.value if token else ''

    def test_admin_index_shows_only_students_teachers_and_groups(self):
        res = self.client.get('/admin/')
        self.assertEqual(res.status_code, 200)
        app_list = admin.site.get_app_list(res.wsgi_request)
        summary = [(a['name'], [m['name'] for m in a['models']]) for a in app_list]
        self.assertEqual(
            summary,
            [
                ('Accounts', ['Students', 'Teachers']),
                ('Authentication and Authorization', ['Groups']),
            ],
        )

    def test_create_student_workflow_and_login(self):
        url = reverse('admin:accounts_student_add')
        token = self._get_csrf(url)
        res = self.client.post(
            url,
            {
                'csrfmiddlewaretoken': token,
                'first_name': 'Karthik',
                'last_name': 'N',
                'username': 'karthik_n',
                'email': 'karthik@example.com',
                'password': 'StrongPassword123!',
                'confirm_password': 'StrongPassword123!',
                'student_id': '23BIT100',
                'class_name': 'BSc IT - II Year',
                'academic_year': '2025-2026',
                'department': 'Computer Science',
            },
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        user = User.objects.get(email='karthik@example.com')
        self.assertTrue(user.is_student)
        self.assertFalse(user.is_teacher)
        self.assertTrue(user.is_active)
        self.assertTrue(user.check_password('StrongPassword123!'))
        self.assertNotEqual(user.password, 'StrongPassword123!')
        self.assertEqual(user.student_profile.student_id, '23BIT100')

        login_client = Client()
        # Login by email works
        r_email = login_client.post('/accounts/login/', {'username': 'karthik@example.com', 'password': 'StrongPassword123!'})
        self.assertEqual(r_email.status_code, 302)
        login_client.logout()
        # Login by Student ID (case-insensitive) works
        r_id = login_client.post('/accounts/login/', {'username': '23bit100', 'password': 'StrongPassword123!'})
        self.assertEqual(r_id.status_code, 302)

        # Duplicate student ID rejected cleanly
        token = self._get_csrf(url)
        dup_res = self.client.post(
            url,
            {
                'csrfmiddlewaretoken': token,
                'first_name': 'Other',
                'last_name': 'Student',
                'email': 'other@example.com',
                'password': 'StrongPassword123!',
                'confirm_password': 'StrongPassword123!',
                'student_id': '23BIT100',
                'class_name': 'BSc IT - II Year',
                'academic_year': '2025-2026',
                'department': 'Computer Science',
            },
        )
        self.assertEqual(dup_res.status_code, 200)
        self.assertContains(dup_res, 'already exists')
        self.assertFalse(User.objects.filter(email='other@example.com').exists())

    def test_create_teacher_workflow_and_login(self):
        url = reverse('admin:accounts_teacher_add')
        token = self._get_csrf(url)
        res = self.client.post(
            url,
            {
                'csrfmiddlewaretoken': token,
                'first_name': 'Meena',
                'last_name': 'S',
                'email': 'meena@example.com',
                'password': 'StrongPassword123!',
                'confirm_password': 'StrongPassword123!',
                'employee_id': 'EMP-200',
                'designation': 'Assistant Professor',
                'department': 'Computer Science',
                'subjects': 'Python, AI',
            },
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        user = User.objects.get(email='meena@example.com')
        self.assertTrue(user.is_teacher)
        self.assertFalse(user.is_student)
        self.assertTrue(user.is_active)
        self.assertTrue(user.check_password('StrongPassword123!'))
        self.assertEqual(user.teacher_profile.employee_id, 'EMP-200')

        login_client = Client()
        # Login by email works
        r_email = login_client.post('/accounts/login/', {'username': 'meena@example.com', 'password': 'StrongPassword123!'})
        self.assertEqual(r_email.status_code, 302)
        login_client.logout()
        # Login by Employee ID (case-insensitive) works
        r_id = login_client.post('/accounts/login/', {'username': 'emp-200', 'password': 'StrongPassword123!'})
        self.assertEqual(r_id.status_code, 302)

    def test_login_rejects_raw_username_when_not_email_or_id(self):
        u = User.objects.create_user(
            username='secret_internal_user',
            email='visible@example.com',
            password='StrongPassword123!',
            is_student=True,
        )
        StudentProfile.objects.create(user=u, student_id='23BIT777')
        c = Client()
        r = c.post('/accounts/login/', {'username': 'secret_internal_user', 'password': 'StrongPassword123!'})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Invalid email / ID or password.')

    def test_password_mismatch_shows_form_error(self):
        url = reverse('admin:accounts_student_add')
        token = self._get_csrf(url)
        res = self.client.post(
            url,
            {
                'csrfmiddlewaretoken': token,
                'first_name': 'Mismatch',
                'last_name': 'Test',
                'username': 'mismatch_user',
                'email': 'mismatch@example.com',
                'password': 'Password123!',
                'confirm_password': 'DifferentPassword123!',
                'student_id': '23BIT101',
                'class_name': 'BSc IT - II Year',
                'academic_year': '2025-2026',
                'department': 'Computer Science',
            },
        )
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Passwords do not match.')
        self.assertFalse(User.objects.filter(username='mismatch_user').exists())

    def test_edit_student_hides_username_and_shows_email(self):
        stu = User.objects.create_user(
            username='edit_stu',
            email='edit_stu@example.com',
            password='Password123!',
            first_name='Edit',
            last_name='Me',
            is_student=True,
        )
        profile = StudentProfile.objects.create(user=stu, student_id='23BIT150')
        url = reverse('admin:accounts_student_change', args=[profile.pk])
        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'edit_stu@example.com')
        self.assertNotContains(res, 'id_username')

    def test_auto_generate_student_id_on_blank_and_prefill(self):
        s1 = User.objects.create_user(
            username='s_seed_1', email='s_seed_1@example.com', password='Password123!', is_student=True
        )
        StudentProfile.objects.create(user=s1, student_id='23BIT004')

        url = reverse('admin:accounts_student_add')
        get_res = self.client.get(url)
        self.assertEqual(get_res.status_code, 200)
        self.assertContains(get_res, 'value="23BIT005"')

        token = get_res.cookies.get('csrftoken').value
        post_res = self.client.post(
            url,
            {
                'csrfmiddlewaretoken': token,
                'first_name': 'Auto',
                'last_name': 'Student',
                'email': 'auto_student@example.com',
                'password': 'StrongPassword123!',
                'confirm_password': 'StrongPassword123!',
                'student_id': '',
                'class_name': 'BSc IT - II Year',
                'academic_year': '2025-2026',
                'department': 'Computer Science',
            },
            follow=True,
        )
        self.assertEqual(post_res.status_code, 200)
        user = User.objects.get(email='auto_student@example.com')
        self.assertEqual(user.student_profile.student_id, '23BIT005')

    def test_auto_generate_employee_id_on_blank_and_prefill(self):
        t1 = User.objects.create_user(
            username='t_seed_1', email='t_seed_1@example.com', password='Password123!', is_teacher=True
        )
        TeacherProfile.objects.create(user=t1, employee_id='EMP-CS-401')

        url = reverse('admin:accounts_teacher_add')
        get_res = self.client.get(url)
        self.assertEqual(get_res.status_code, 200)
        self.assertContains(get_res, 'value="EMP-CS-402"')

        token = get_res.cookies.get('csrftoken').value
        post_res = self.client.post(
            url,
            {
                'csrfmiddlewaretoken': token,
                'first_name': 'Auto',
                'last_name': 'Teacher',
                'email': 'auto_teacher@example.com',
                'password': 'StrongPassword123!',
                'confirm_password': 'StrongPassword123!',
                'employee_id': '',
                'designation': 'Assistant Professor',
                'department': 'Computer Science',
                'subjects': 'OS',
            },
            follow=True,
        )
        self.assertEqual(post_res.status_code, 200)
        user = User.objects.get(email='auto_teacher@example.com')
        self.assertEqual(user.teacher_profile.employee_id, 'EMP-CS-402')


class GroupChatPermissionTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(
            username='t1', email='t1@example.com', password='Password123!', is_teacher=True
        )
        TeacherProfile.objects.create(user=self.teacher, employee_id='EMP001')

        self.stu_allowed = User.objects.create_user(
            username='s1', email='s1@example.com', password='Password123!', is_student=True
        )
        StudentProfile.objects.create(user=self.stu_allowed, student_id='S001')

        self.stu_readonly = User.objects.create_user(
            username='s2', email='s2@example.com', password='Password123!', is_student=True
        )
        StudentProfile.objects.create(user=self.stu_readonly, student_id='S002')

        self.group = AcademicGroup.objects.create(
            name='BSc IT - II Year', target_class='BSc IT - II Year', teacher=self.teacher
        )
        GroupMember.objects.create(group=self.group, student=self.stu_allowed, can_chat=True)
        GroupMember.objects.create(group=self.group, student=self.stu_readonly, can_chat=False)

    def test_permissions_enforced_server_side(self):
        c = Client()
        c.force_login(self.teacher)
        r = c.post('/api/messages/send/', {'group_id': self.group.id, 'content': 'Hello class'})
        self.assertEqual(r.status_code, 200)

        c.force_login(self.stu_allowed)
        r = c.post('/api/messages/send/', {'group_id': self.group.id, 'content': 'Noted sir'})
        self.assertEqual(r.status_code, 200)

        c.force_login(self.stu_readonly)
        r = c.post('/api/messages/send/', {'group_id': self.group.id, 'content': 'Sneaky msg'})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(Message.objects.filter(group=self.group).count(), 2)

        # Read-only student can still read all messages
        r_thread = c.get(f'/api/messages/group/{self.group.id}/')
        self.assertEqual(r_thread.status_code, 200)
        self.assertEqual(len(r_thread.json()['messages']), 2)
        self.assertFalse(r_thread.json()['user_can_chat'])

    def test_attachment_only_last_message_label(self):
        Message.objects.create(
            group=self.group,
            sender=self.teacher,
            content='',
            attachment=SimpleUploadedFile('notes.pdf', b'%PDF-1.4 test'),
        )
        c = Client()
        c.force_login(self.stu_readonly)
        r = c.get('/api/messages/groups/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['groups'][0]['last_message'], 'Attached File')

    def test_chat_rejects_executable_attachment(self):
        c = Client()
        c.force_login(self.teacher)
        bad_file = SimpleUploadedFile('malware.exe', b'MZ')
        r = c.post('/api/messages/send/', {'group_id': self.group.id, 'content': '', 'attachment': bad_file})
        self.assertEqual(r.status_code, 400)


class FileValidatorTests(TestCase):
    def test_rejects_disallowed_extensions(self):
        bad = SimpleUploadedFile('script.py', b'print(1)')
        ok, err = validate_uploaded_file(bad, ALLOWED_ACADEMIC_EXTENSIONS)
        self.assertFalse(ok)
        self.assertIn('.py', err)

        good = SimpleUploadedFile('doc.pdf', b'%PDF')
        ok, err = validate_uploaded_file(good, ALLOWED_CHAT_EXTENSIONS)
        self.assertTrue(ok)
        self.assertIsNone(err)


class SessionAndCsrfUXTests(TestCase):
    def setUp(self):
        self.stu = User.objects.create_user(
            username='stu_one', email='stu_one@example.com', password='Password123!', is_student=True
        )
        StudentProfile.objects.create(user=self.stu, student_id='23BIT501')
        self.tea = User.objects.create_user(
            username='tea_one', email='tea_one@example.com', password='Password123!', is_teacher=True
        )
        TeacherProfile.objects.create(user=self.tea, employee_id='EMP-CS-501')

    def test_login_page_sets_no_store_headers(self):
        res = self.client.get('/accounts/login/')
        self.assertEqual(res.status_code, 200)
        cc = res.headers.get('Cache-Control', '')
        self.assertIn('no-store', cc)
        self.assertIn('no-cache', cc)
        self.assertIn('private', cc)

    def test_stale_csrf_on_login_redirects_gracefully_without_logging_in(self):
        c = Client(enforce_csrf_checks=True)
        res = c.post(
            '/accounts/login/',
            {'csrfmiddlewaretoken': 'stale-token-value', 'username': '23BIT501', 'password': 'Password123!'},
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Please sign in again.')
        self.assertFalse(res.wsgi_request.user.is_authenticated)

    def test_stale_csrf_on_api_returns_json_403(self):
        c = Client(enforce_csrf_checks=True)
        c.force_login(self.stu)
        res = c.post('/api/messages/send/', {'group_id': 1, 'content': 'hi'})
        self.assertEqual(res.status_code, 403)
        self.assertFalse(res.json()['success'])

    def test_post_login_switches_account_when_already_logged_in(self):
        c = Client()
        c.force_login(self.tea)
        res = c.post('/accounts/login/', {'username': '23BIT501', 'password': 'Password123!'})
        self.assertEqual(res.status_code, 302)
        dash = c.get('/dashboard/')
        self.assertEqual(dash.wsgi_request.user.id, self.stu.id)
