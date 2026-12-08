from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from trainers.models import TrainerProfile, TrainerDemoVideo, TrainerMaterial, TrainerInquiry

User = get_user_model()


class TrainerAppTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email='mentor@test.com',
            full_name='Master Mentor',
            password='Password123!'
        )
        self.trainer = TrainerProfile.objects.create(
            user=self.user,
            full_name='Dr. Elena Vance',
            headline='Staff AI Architect @ DeepMind',
            bio='12+ years building distributed neural models.',
            current_company='DeepMind',
            current_role='Staff AI Architect',
            years_of_experience=12,
            expertise_areas=['Machine Learning', 'Python', 'Distributed Systems'],
            is_verified=True,
            is_featured=True
        )
        self.video = TrainerDemoVideo.objects.create(
            trainer=self.trainer,
            title='Staff Machine Learning Interview: Scaling Transformers',
            youtube_url='https://www.youtube.com/watch?v=rw4s4M3hFfs',
            topic='Machine Learning',
            duration_minutes=35,
            difficulty='Advanced'
        )
        self.material = TrainerMaterial.objects.create(
            trainer=self.trainer,
            title='Distributed ML & PyTorch Scaling Cheat Sheet',
            category='Cheat Sheet',
            file_type='PDF',
            file_size_mb=2.5,
            external_link='https://example.com/cheatsheet.pdf'
        )

    def test_trainer_slug_and_profile_image(self):
        self.assertEqual(self.trainer.slug, 'dr-elena-vance')
        self.assertTrue(len(self.trainer.profile_image_url) > 0)

    def test_youtube_video_id_property(self):
        self.assertEqual(self.video.youtube_video_id, 'rw4s4M3hFfs')

    def test_trainer_directory_view(self):
        res = self.client.get(reverse('trainer_directory'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Elena Vance')
        self.assertContains(res, 'DeepMind')

    def test_trainer_detail_view(self):
        res = self.client.get(reverse('trainer_detail', kwargs={'slug': self.trainer.slug}))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Staff Machine Learning Interview')
        self.assertContains(res, 'PyTorch Scaling Cheat Sheet')

    def test_candidate_inquiry_submission(self):
        inquiry_data = {
            'inquiry_submit': '1',
            'candidate_name': 'Candidate Bob',
            'candidate_email': 'bob@candidate.com',
            'candidate_phone': '+1 555-0199',
            'target_role': 'Machine Learning Engineer',
            'message': 'Hi Dr. Elena, I would love a 1-on-1 mock interview focused on distributed training.',
            'preferred_date': '2026-11-01'
        }
        res = self.client.post(
            reverse('trainer_detail', kwargs={'slug': self.trainer.slug}),
            data=inquiry_data,
            follow=True
        )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(TrainerInquiry.objects.filter(candidate_email='bob@candidate.com').exists())

    def test_trainer_material_download_counter(self):
        initial_downloads = self.material.downloads_count
        res = self.client.get(reverse('trainer_material_download', kwargs={'pk': self.material.pk}))
        self.assertEqual(res.status_code, 302)  # Redirects to external_link
        self.material.refresh_from_db()
        self.assertEqual(self.material.downloads_count, initial_downloads + 1)

    def test_trainer_dashboard_authenticated(self):
        self.client.force_login(self.user)
        res = self.client.get(reverse('trainer_dashboard'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Trainer Console')
        self.assertContains(res, 'Dr. Elena Vance')
