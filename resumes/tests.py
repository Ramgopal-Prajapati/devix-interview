from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
import json

from resumes.models import Resume
from resumes.ai_enhancer import calculate_ats_score, enhance_professional_summary, enhance_bullet_point

User = get_user_model()


class ResumeBuilderTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email='testresume@example.com',
            password='testpassword123',
            full_name='Test Candidate'
        )

    def test_calculate_ats_score(self):
        sample_data = {
            'full_name': 'Test Candidate',
            'email': 'test@example.com',
            'phone': '+1234567890',
            'location': 'Bengaluru, India',
            'linkedin_url': 'https://linkedin.com/in/test',
            'summary': 'Senior Full Stack Software Engineer with 5+ years of experience designing scalable microservices in Python, Django, and React. Improved API throughput by 35%.',
            'experiences': [
                {
                    'role_title': 'Senior Software Engineer',
                    'company_name': 'Tech Corp',
                    'bullets': [
                        'Spearheaded migration of monolith to microservices, reducing AWS infrastructure costs by 28%.',
                        'Engineered asynchronous background job queues processing 1.2M daily transactions using Redis and Celery.'
                    ]
                }
            ],
            'educations': [
                {
                    'degree': 'B.Tech in Computer Science',
                    'institution': 'Indian Institute of Technology'
                }
            ],
            'skills': ['Python', 'Django', 'React', 'Docker', 'PostgreSQL', 'Redis', 'AWS', 'REST APIs'],
            'projects': [
                {
                    'title': 'High Throughput URL Shortener',
                    'description': 'Built scalable URL shortening service capable of 50K QPS with consistent hashing.'
                }
            ],
            'certifications': ['AWS Certified Solutions Architect']
        }
        result = calculate_ats_score(sample_data)
        self.assertGreaterEqual(result['score'], 70)
        self.assertTrue(len(result['feedback']) >= 0)
        self.assertTrue(len(result['strengths']) > 0)

    def test_ai_enhancers(self):
        summary = enhance_professional_summary(
            "I am a developer who worked on backend APIs",
            "Python Backend Developer",
            ["Python", "Django", "PostgreSQL", "Docker"]
        )
        self.assertIn("Python", summary)
        self.assertGreater(len(summary), 50)

        bullet = enhance_bullet_point(
            job_title="Backend Engineer",
            raw_bullet="wrote APIs for customer login"
        )
        self.assertTrue(any(word in bullet.lower() for word in ['architected', 'spearheaded', 'engineered', 'streamlined', 'optimized', 'implemented', 'accelerated']))

    def test_save_resume_endpoint(self):
        self.client.login(email='testresume@example.com', password='testpassword123')
        payload = {
            'title': 'Senior Python Engineer Resume',
            'template_style': 'modern',
            'color_theme': 'cyan',
            'full_name': 'Test Candidate',
            'email': 'testresume@example.com',
            'phone': '+91 9876543210',
            'location': 'New Delhi, India',
            'target_role': 'Senior Backend Engineer',
            'summary': 'Passionate engineer optimizing backend distributed systems.',
            'experiences': [{'role_title': 'Lead Dev', 'company_name': 'DeviX', 'bullets': ['Scaled system by 40%']}],
            'educations': [{'degree': 'B.Tech', 'institution': 'Delhi Tech Univ'}],
            'skills': ['Python', 'Django', 'PostgreSQL'],
            'projects': [],
            'certifications': []
        }
        res = self.client.post(
            reverse('api_resume_save'),
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get('success'))
        self.assertTrue(Resume.objects.filter(user=self.user, title='Senior Python Engineer Resume').exists())

    def test_auto_generate_resume_endpoint(self):
        payload = {
            'full_name': 'Ananya Roy',
            'target_role': 'Full Stack Software Engineer',
            'years_of_experience': 3,
            'key_skills': 'React, Python, Django, PostgreSQL, Docker',
            'template_choice': 'modern'
        }
        res = self.client.post(
            reverse('api_resume_auto_generate'),
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get('success'))
        resume_data = data.get('resume')
        self.assertEqual(resume_data['full_name'], 'Ananya Roy')
        self.assertIn('React', resume_data['skills']['technical_skills'])
        self.assertTrue(len(resume_data['experiences']) >= 2)
        self.assertGreaterEqual(data.get('ats_eval', {}).get('score', 0), 80)

    def test_resume_idor_and_csrf_protection(self):
        from django.contrib.auth import get_user_model
        from django.test import Client
        User = get_user_model()
        owner_resume = Resume.objects.create(
            user=self.user,
            title='Private Owner Resume',
            target_role='Backend Engineer',
            full_name='Owner User',
            email='owner@example.com'
        )
        other_user = User.objects.create_user(
            email='other_resume_user@example.com',
            full_name='Other User',
            password='DeviX@SuperSecure2026!'
        )

        # Anonymous cannot view or overwrite owner's resume
        self.client.logout()
        self.assertEqual(self.client.get(reverse('resume_builder_edit', args=[owner_resume.id])).status_code, 404)
        self.assertEqual(self.client.get(reverse('resume_preview', args=[owner_resume.id])).status_code, 404)

        # Another authenticated user cannot view or overwrite owner's resume
        self.client.force_login(other_user)
        self.assertEqual(self.client.get(reverse('resume_builder_edit', args=[owner_resume.id])).status_code, 404)
        self.assertEqual(self.client.get(reverse('resume_preview', args=[owner_resume.id])).status_code, 404)
        overwrite_res = self.client.post(
            reverse('api_resume_save'),
            data=json.dumps({'id': owner_resume.id, 'full_name': 'Hacked Name'}),
            content_type='application/json'
        )
        self.assertEqual(overwrite_res.status_code, 404)
        owner_resume.refresh_from_db()
        self.assertEqual(owner_resume.full_name, 'Owner User')

        # CSRF check enforced on resume save API
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_resp = csrf_client.post(
            reverse('api_resume_save'),
            data=json.dumps({'full_name': 'No CSRF'}),
            content_type='application/json'
        )
        self.assertEqual(csrf_resp.status_code, 403)

