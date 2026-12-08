from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from accounts.models import UserProfile, UserConsent

User = get_user_model()


class AuthenticationAndSecurityTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.strong_password = "DeviX@SuperSecure2026!"
        self.candidate = User.objects.create_user(
            email="candidate1@test.com",
            full_name="Candidate One",
            password=self.strong_password
        )
        self.candidate_profile = UserProfile.objects.create(
            user=self.candidate,
            role="student",
            experience_level="fresher",
            education_level="bachelors",
            interview_category="technical"
        )

        self.candidate2 = User.objects.create_user(
            email="candidate2@test.com",
            full_name="Candidate Two",
            password=self.strong_password
        )
        self.candidate2_profile = UserProfile.objects.create(
            user=self.candidate2,
            role="professional",
            experience_level="1-3",
            education_level="bachelors",
            interview_category="technical"
        )

        self.admin_user = User.objects.create_superuser(
            email="admin@test.com",
            full_name="Admin User",
            password=self.strong_password
        )

    def test_custom_user_email_unique(self):
        """User model enforces email uniqueness."""
        with self.assertRaises(Exception):
            User.objects.create_user(
                email="candidate1@test.com",
                full_name="Duplicate User",
                password=self.strong_password
            )

    def test_registration_flow_success(self):
        """Candidate can register with valid parameters satisfying password complexity."""
        response = self.client.post(reverse('register'), {
            'full_name': 'New Candidate',
            'email': 'newcandidate@test.com',
            'password': 'SecurePassword@1234',
            'confirm_password': 'SecurePassword@1234',
            'role': 'student',
            'education_level': 'bachelors',
            'experience_level': 'fresher',
            'interview_category': 'technical',
            'terms_consent': True
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(email='newcandidate@test.com').exists())

    def test_registration_rejects_weak_password(self):
        """Registration rejects passwords under 12 characters or lacking complexity."""
        response = self.client.post(reverse('register'), {
            'full_name': 'Weak User',
            'email': 'weak@test.com',
            'password': 'short',
            'confirm_password': 'short',
            'role': 'student',
            'education_level': 'bachelors',
            'experience_level': 'fresher',
            'interview_category': 'technical',
            'terms_consent': True
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email='weak@test.com').exists())

    def test_email_login_success(self):
        """User can log in using email and password."""
        response = self.client.post(reverse('login'), {
            'email': 'candidate1@test.com',
            'password': self.strong_password
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('dashboard'))

    def test_non_staff_cannot_access_mainadmin(self):
        """Normal candidate cannot access /mainadmin/ dashboard."""
        self.client.login(email='candidate1@test.com', password=self.strong_password)
        response = self.client.get(reverse('mainadmin_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertTrue('/mainadmin/login/' in response.url)

    def test_staff_can_access_mainadmin(self):
        """Administrator can access /mainadmin/ dashboard."""
        self.client.login(email='admin@test.com', password=self.strong_password)
        response = self.client.get(reverse('mainadmin_dashboard'))
        self.assertEqual(response.status_code, 200)

    def test_profile_edit_with_voice_and_portfolio_options(self):
        """Candidate can update profile with preferred voice, pitch, rate, skills and links."""
        self.client.login(email='candidate1@test.com', password=self.strong_password)
        response = self.client.post(reverse('edit_profile'), {
            'full_name': 'Candidate One Updated',
            'role': 'professional',
            'mobile_number': '+91 9988776655',
            'address_city': 'Bengaluru',
            'education_level': 'masters',
            'college_or_organization': 'IIT Madras',
            'experience_level': '3-5',
            'interview_category': 'technical',
            'target_role': 'Senior Python Developer',
            'target_company': 'Google',
            'primary_skills': 'Python, Django, PostgreSQL, Docker',
            'bio': 'Passionate engineer specializing in distributed systems.',
            'github_url': 'https://github.com/candidate1',
            'linkedin_url': 'https://linkedin.com/in/candidate1',
            'portfolio_url': 'https://candidate1.dev',
            'preferred_voice': 'Microsoft Heera Online (Natural) - English (India)',
            'voice_pitch': 1.18,
            'voice_speed': 0.90,
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('profile'))

        self.candidate_profile.refresh_from_db()
        self.assertEqual(self.candidate_profile.target_company, 'Google')
        self.assertEqual(self.candidate_profile.preferred_voice, 'Microsoft Heera Online (Natural) - English (India)')
        self.assertEqual(self.candidate_profile.voice_pitch, 1.18)
        self.assertEqual(self.candidate_profile.voice_speed, 0.90)
        self.assertEqual(self.candidate_profile.github_url, 'https://github.com/candidate1')

    def test_login_rejects_external_next_redirect(self):
        from django.core.cache import cache
        cache.clear()
        response = self.client.post(
            reverse('login') + '?next=https://evil.example.com/phish',
            {'email': 'candidate1@test.com', 'password': self.strong_password}
        )
        self.assertRedirects(response, reverse('dashboard'))

    def test_admin_login_hardening_and_rate_limit(self):
        from django.core.cache import cache
        cache.clear()
        get_resp = self.client.get(reverse('mainadmin_login'))
        self.assertEqual(get_resp.status_code, 200)
        html = get_resp.content.decode('utf-8')
        self.assertNotIn('admin@devix.com', html)
        self.assertNotIn('DeviX@Admin2026!', html)
        self.assertNotIn('btnAutoFillAdmin', html)
        self.assertIn('type="text"', html)

        for _ in range(5):
            r = self.client.post(reverse('mainadmin_login'), {'email': 'Devix@interviewbyramsir123', 'password': 'WrongPassword1!'})
            self.assertEqual(r.status_code, 200)

        locked_resp = self.client.post(reverse('mainadmin_login'), {'email': 'Devix@interviewbyramsir123', 'password': 'WrongPassword1!'})
        self.assertEqual(locked_resp.status_code, 429)
        cache.clear()

