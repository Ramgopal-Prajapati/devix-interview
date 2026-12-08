from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from courses.models import Course, Lesson, CourseEnrollment

User = get_user_model()


class CourseAndPaymentSecurityTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.password = "DeviX@SuperSecure2026!"
        self.candidate = User.objects.create_user(
            email="candidate@test.com",
            full_name="Course Learner",
            password=self.password
        )

        self.free_course = Course.objects.create(
            title="Free Python Basics",
            slug="free-python-basics",
            price=0.00,
            is_free=True,
            is_published=True
        )
        self.free_lesson = Lesson.objects.create(
            course=self.free_course,
            title="Introduction to Syntax",
            order=1,
            content="Lesson content for free course"
        )

        self.paid_course = Course.objects.create(
            title="Full Stack Accelerator",
            slug="full-stack-accelerator",
            price=49.00,
            is_free=False,
            is_published=True
        )
        self.admin_user = User.objects.create_superuser(
            email="admin@devix.internal",
            full_name="Admin Supervisor",
            password=self.password
        )
        self.paid_lesson = Lesson.objects.create(
            course=self.paid_course,
            title="Production Architecture",
            order=1,
            content="Restricted lesson content for paid course",
            is_preview=False
        )

    def test_free_course_enrollment_auto_unlocked(self):
        """Free course enrolls immediately with is_paid=True."""
        self.client.login(email="candidate@test.com", password=self.password)
        response = self.client.get(reverse('enroll_course', kwargs={'slug': self.free_course.slug}))
        self.assertEqual(response.status_code, 302)

        enrollment = CourseEnrollment.objects.get(user=self.candidate, course=self.free_course)
        self.assertTrue(enrollment.is_paid)

    def test_paid_course_restricted_without_server_verification(self):
        """Paid course lesson cannot be accessed without server-verified payment."""
        self.client.login(email="candidate@test.com", password=self.password)
        # Attempt to access paid lesson without payment
        response = self.client.get(reverse('lesson_view', kwargs={'slug': self.paid_course.slug, 'order': 1}))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('course_detail', kwargs={'slug': self.paid_course.slug}))

    def test_paid_course_unlocked_via_server_checkout(self):
        """Candidate submits course purchase request, and admin assigns access."""
        self.client.login(email="candidate@test.com", password=self.password)
        response = self.client.post(
            reverse('course_checkout', kwargs={'slug': self.paid_course.slug}),
            {'request_notes': 'UPI Ref: 9876543210'}
        )
        self.assertEqual(response.status_code, 302)

        enrollment = CourseEnrollment.objects.get(user=self.candidate, course=self.paid_course)
        # Initially pending admin review
        self.assertEqual(enrollment.status, 'pending')
        self.assertFalse(enrollment.is_paid)
        self.assertEqual(enrollment.request_notes, 'UPI Ref: 9876543210')

        # While pending, restricted lesson cannot be accessed
        pending_res = self.client.get(reverse('lesson_view', kwargs={'slug': self.paid_course.slug, 'order': 1}))
        self.assertEqual(pending_res.status_code, 302)

        # Admin logs in and approves/assigns course
        self.client.login(email="admin@devix.internal", password=self.password)
        assign_res = self.client.post(
            reverse('mainadmin_course_request_action', kwargs={'enrollment_id': enrollment.id, 'action': 'assign'})
        )
        self.assertEqual(assign_res.status_code, 302)

        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, 'assigned')
        self.assertTrue(enrollment.is_paid)
        self.assertEqual(enrollment.assigned_by, self.admin_user)

        # Now candidate can access the lesson
        self.client.login(email="candidate@test.com", password=self.password)
        lesson_res = self.client.get(reverse('lesson_view', kwargs={'slug': self.paid_course.slug, 'order': 1}))
        self.assertEqual(lesson_res.status_code, 200)

    def test_paid_course_not_assigned_by_admin(self):
        """Admin marks request as rejected / Not Assigned."""
        self.client.login(email="candidate@test.com", password=self.password)
        self.client.post(reverse('course_checkout', kwargs={'slug': self.paid_course.slug}))
        enrollment = CourseEnrollment.objects.get(user=self.candidate, course=self.paid_course)

        # Admin rejects
        self.client.login(email="admin@devix.internal", password=self.password)
        reject_res = self.client.post(
            reverse('mainadmin_course_request_action', kwargs={'enrollment_id': enrollment.id, 'action': 'reject'})
        )
        self.assertEqual(reject_res.status_code, 302)

        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, 'rejected')
        self.assertFalse(enrollment.is_paid)

