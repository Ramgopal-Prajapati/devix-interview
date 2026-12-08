import json
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from ads.models import Advertisement
from notifications.models import Notification

User = get_user_model()


class AdvertisementModelTests(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(email='cand1@example.com', full_name='Candidate One', password='password123')
        self.user2 = User.objects.create_user(email='cand2@example.com', full_name='Candidate Two', password='password123')

        self.ad = Advertisement.objects.create(
            title="Premium Mock Interviews",
            subtitle="Get prepared with FAANG staff engineers",
            content="Exclusive 50% discount for this weekend only.",
            display_type="both",
            badge_text="50% OFF",
            badge_color="amber",
            cta_text="Claim Offer",
            cta_url="https://example.com/claim",
            is_active=True,
            priority=10,
        )

    def test_ad_creation_and_defaults(self):
        self.assertEqual(self.ad.title, "Premium Mock Interviews")
        self.assertTrue(self.ad.is_active)
        self.assertEqual(self.ad.impressions_count, 0)
        self.assertEqual(self.ad.clicks_count, 0)
        self.assertEqual(self.ad.ctr, 0.0)

    def test_ctr_calculation(self):
        self.ad.impressions_count = 200
        self.ad.clicks_count = 15
        self.assertEqual(self.ad.ctr, 7.5)

    def test_record_impression_and_click(self):
        self.ad.record_impression()
        self.assertEqual(self.ad.impressions_count, 1)

        self.ad.record_click()
        self.assertEqual(self.ad.clicks_count, 1)

    def test_broadcast_notification_to_users(self):
        count = self.ad.broadcast_notification_to_users()
        self.assertGreaterEqual(count, 2)
        
        # Verify notification was received by user1
        notif = Notification.objects.filter(user=self.user1, notification_type='ad').first()
        self.assertIsNotNone(notif)
        self.assertIn("Premium Mock Interviews", notif.title)
        self.assertEqual(notif.link, f"/ads/click/{self.ad.id}/")


class AdvertisementPublicViewsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.ad = Advertisement.objects.create(
            title="Test Banner Ad",
            display_type="popup",
            cta_url="https://example.com/test-target",
            is_active=True,
            priority=5,
        )

    def test_ad_click_view_redirects_and_increments(self):
        url = reverse('ad_click', args=[self.ad.pk])
        response = self.client.get(url)
        self.assertRedirects(response, "https://example.com/test-target", fetch_redirect_response=False)
        
        self.ad.refresh_from_db()
        self.assertEqual(self.ad.clicks_count, 1)

    def test_ad_impression_api_view(self):
        url = reverse('ad_impression_api', args=[self.ad.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get('success'))
        self.assertEqual(data.get('impressions'), 1)

        self.ad.refresh_from_db()
        self.assertEqual(self.ad.impressions_count, 1)

    def test_ad_dismiss_api_view(self):
        url = reverse('ad_dismiss_api', args=[self.ad.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get('success'))

        session = self.client.session
        self.assertIn(self.ad.pk, session.get('devix_dismissed_ads', []))


class AdvertisementAdminManagementTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_superuser(
            email='admin@example.com',
            full_name='Admin User',
            password='adminpassword123'
        )
        self.client.force_login(self.admin)
        
        self.ad = Advertisement.objects.create(
            title="Summer Bootcamp Sale",
            display_type="popup",
            cta_text="Enroll Now",
            cta_url="https://devix.ai/bootcamp",
            is_active=True,
            priority=1,
        )

    def test_admin_ads_list_view(self):
        url = reverse('mainadmin_ads')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Summer Bootcamp Sale")

    def test_admin_ad_create_view(self):
        url = reverse('mainadmin_ad_create')
        post_data = {
            'title': 'New AI Resume Feature',
            'subtitle': 'Build ATS Friendly Resumes in seconds',
            'content': 'Test your resume score against AI interview benchmarks.',
            'display_type': 'both',
            'badge_text': 'NEW FEATURE',
            'badge_color': 'emerald',
            'cta_text': 'Try Free',
            'cta_url': '/resumes/',
            'priority': 20,
            'is_active': 'on',
        }
        response = self.client.post(url, post_data)
        self.assertRedirects(response, reverse('mainadmin_ads'))
        self.assertTrue(Advertisement.objects.filter(title='New AI Resume Feature').exists())

    def test_admin_ad_toggle_view(self):
        self.assertTrue(self.ad.is_active)
        url = reverse('mainadmin_ad_toggle', args=[self.ad.pk])
        response = self.client.get(url)
        self.assertRedirects(response, reverse('mainadmin_ads'))
        
        self.ad.refresh_from_db()
        self.assertFalse(self.ad.is_active)

    def test_admin_ad_broadcast_view(self):
        User.objects.create_user(email='rec@example.com', full_name='Broadcast Recipient', password='pw')
        url = reverse('mainadmin_ad_broadcast', args=[self.ad.pk])
        response = self.client.get(url)
        self.assertRedirects(response, reverse('mainadmin_ads'))

        notifs = Notification.objects.filter(notification_type='ad')
        self.assertTrue(notifs.exists())

    def test_ad_click_rejects_javascript_scheme_and_csrf_enforced(self):
        unsafe_ad = Advertisement.objects.create(
            title="Unsafe CTA Ad",
            display_type="popup",
            cta_text="Click",
            cta_url="javascript:alert(1)",
            is_active=True,
            priority=1,
        )
        resp = self.client.get(reverse('ad_click', args=[unsafe_ad.pk]))
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp['Location'], '/')

        csrf_client = Client(enforce_csrf_checks=True)
        imp_resp = csrf_client.post(reverse('ad_impression_api', args=[unsafe_ad.pk]))
        self.assertEqual(imp_resp.status_code, 403)

