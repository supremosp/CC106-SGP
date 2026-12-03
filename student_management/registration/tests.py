from datetime import date

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User

from .models import Student


class StudentDirectoryTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username='staff-test',
            password='test-password',
            is_staff=True,
        )
        self.non_staff = User.objects.create_user(
            username='student-test',
            password='test-password',
            is_staff=False,
        )
        self.student = Student.objects.create(
            student_id='SRCC-TEST-001',
            first_name='Alex',
            last_name='Santos',
            gender='Male',
            date_of_birth=date(2004, 2, 15),
            contact_number='09170000001',
        )

    def test_directory_lists_student(self):
        self.client.login(username='staff-test', password='test-password')
        response = self.client.get(reverse('student_list'))
        self.assertContains(response, 'Alex')

    def test_search_filters_by_name(self):
        self.client.login(username='staff-test', password='test-password')
        response = self.client.get(reverse('student_list'), {'q': 'Santos'})
        self.assertContains(response, 'SRCC-TEST-001')

    def test_create_requires_valid_fields(self):
        self.client.login(username='staff-test', password='test-password')
        response = self.client.post(reverse('student_create'), {})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors)
        self.assertEqual(Student.objects.count(), 1)

    def test_delete_requires_post(self):
        self.client.login(username='staff-test', password='test-password')
        response = self.client.get(
            reverse('student_delete', args=[self.student.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Student.objects.filter(pk=self.student.pk).exists())

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse('student_list'))
        self.assertRedirects(
            response,
            '/login/?next=/registration/students/',
            fetch_redirect_response=False,
        )

    def test_non_staff_user_cannot_open_dashboard(self):
        self.client.login(username='student-test', password='test-password')
        response = self.client.get(reverse('staff_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

    def test_staff_dashboard_displays_username(self):
        self.client.login(username='staff-test', password='test-password')
        response = self.client.get(reverse('staff_dashboard'))
        self.assertContains(response, 'staff-test')

    def test_dashboard_summaries_and_search(self):
        Student.objects.create(
            student_id='SRCC-TEST-002',
            first_name='Jamie',
            last_name='Reyes',
            gender='Female',
            date_of_birth=date(2003, 11, 8),
            contact_number='09170000002',
        )
        self.client.login(username='staff-test', password='test-password')

        response = self.client.get(
            reverse('staff_dashboard'),
            {'q': 'Jamie'},
        )

        self.assertEqual(response.context['total_students'], 2)
        self.assertEqual(response.context['male_students'], 1)
        self.assertEqual(response.context['female_students'], 1)
        self.assertEqual(response.context['male_percent'], 50)
        self.assertEqual(response.context['female_percent'], 50)
        self.assertContains(response, 'Jamie')
        self.assertNotContains(response, 'Alex')

    def test_dashboard_percentages_are_zero_without_students(self):
        Student.objects.all().delete()
        self.client.login(username='staff-test', password='test-password')

        response = self.client.get(reverse('staff_dashboard'))

        self.assertEqual(response.context['total_students'], 0)
        self.assertEqual(response.context['male_percent'], 0)
        self.assertEqual(response.context['female_percent'], 0)
