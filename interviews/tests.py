import json
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from question_bank.models import JobRole, Skill, Question, QuestionSkill
from interviews.models import (
    InterviewConfiguration, InterviewSession, InterviewSection,
    InterviewQuestion, CandidateAnswer, AnswerEvaluation, InterviewReport,
    DemoInterview
)
from ai_engine.adaptive import AdaptiveInterviewEngine
from ai_engine.providers import AIProviderFactory

User = get_user_model()


class InterviewEngineAndSecurityTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.password = "DeviX@SuperSecure2026!"

        self.candidate1 = User.objects.create_user(
            email="candidate1@test.com",
            full_name="Alice Engineer",
            password=self.password
        )
        self.candidate2 = User.objects.create_user(
            email="candidate2@test.com",
            full_name="Bob Developer",
            password=self.password
        )

        # Create Job Role and Skills
        self.role = JobRole.objects.create(
            name="Python Developer",
            category="technical",
            description="Backend Python"
        )
        self.skill_python = Skill.objects.create(
            name="Python",
            category="technical"
        )
        self.skill_sql = Skill.objects.create(
            name="SQL",
            category="technical"
        )

        # Create Question Bank Questions
        self.q1 = Question.objects.create(
            section_type="technical",
            job_role=self.role,
            difficulty="intermediate",
            question_type="spoken",
            question_text="Explain Python list comprehension versus map.",
            expected_answer="List comprehension is concise, expressive, and generates a list. Map returns an iterator.",
            rubric_json={"correctness": 50, "clarity": 50},
            is_active=True
        )
        QuestionSkill.objects.create(question=self.q1, skill=self.skill_python)

        self.q2 = Question.objects.create(
            section_type="technical",
            job_role=self.role,
            difficulty="intermediate",
            question_type="spoken",
            question_text="How do SQL index structures accelerate query execution?",
            expected_answer="B-trees enable logarithmic search time avoiding full table scans.",
            rubric_json={"correctness": 50, "clarity": 50},
            is_active=True
        )
        QuestionSkill.objects.create(question=self.q2, skill=self.skill_sql)

        # Setup interview config and session for Candidate 1
        self.config1 = InterviewConfiguration.objects.create(
            user=self.candidate1,
            category="technical",
            job_role=self.role,
            experience_level="1-3",
            difficulty="intermediate",
            language="en",
            duration_minutes=30
        )
        self.config1.skills.set([self.skill_python, self.skill_sql])

        self.session1 = InterviewSession.objects.create(
            user=self.candidate1,
            configuration=self.config1,
            status="in_progress"
        )
        AdaptiveInterviewEngine.generate_interview_plan(self.session1)

    def test_interview_plan_generation(self):
        """Plan generates sections and populates questions for the session."""
        self.assertGreater(self.session1.sections.count(), 0)
        self.assertGreater(self.session1.questions.count(), 0)

        first_q = self.session1.questions.first()
        self.assertEqual(first_q.status, 'current')

    def test_answer_submission_and_rule_based_evaluation(self):
        """Candidate submits answer and receives rubric score and feedback without external API dependencies."""
        self.client.login(email="candidate1@test.com", password=self.password)
        first_q = self.session1.questions.first()

        response = self.client.post(
            reverse('api_submit_answer', kwargs={'session_id': self.session1.id}),
            data=json.dumps({
                'question_id': first_q.id,
                'answer_text': 'List comprehension is concise and generates a list while map returns an iterator object.',
                'duration_seconds': 35
            }),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('evaluation', data)
        self.assertGreaterEqual(data['evaluation']['score'], 20.0)

        first_q.refresh_from_db()
        self.assertEqual(first_q.status, 'answered')

    def test_candidate_data_isolation(self):
        """Candidate 2 cannot access Candidate 1's interview report."""
        self.client.login(email="candidate2@test.com", password=self.password)
        response = self.client.get(reverse('interview_report', kwargs={'session_id': self.session1.id}))
        # Redirected or blocked due to object-level access check
        self.assertEqual(response.status_code, 302)

    def test_pdf_report_download(self):
        """Candidate 1 can download ReportLab PDF report."""
        self.client.login(email="candidate1@test.com", password=self.password)
        response = self.client.get(reverse('interview_download_pdf', kwargs={'session_id': self.session1.id}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('DeviX_Report_Session_', response['Content-Disposition'])

    def test_zero_hindi_in_interview_questions(self):
        """Verify all generated questions are 100% pure English with zero Hindi words."""
        hindi_keywords = ['kya', 'aap', 'pehle', 'chaliye', 'karein', 'sahi', 'hain', 'bilkul', 'kaise', 'batana', 'bolo']
        all_questions = self.session1.questions.all()
        for q in all_questions:
            q_lower = q.question_text.lower()
            for kw in hindi_keywords:
                self.assertNotIn(f" {kw} ", f" {q_lower} ", f"Question '{q.question_text}' contains Hindi keyword '{kw}'")

    def test_direct_finish_interview_redirects_to_report(self):
        """Candidate can end interview via direct finish/complete route and get redirected to report."""
        self.client.login(email="candidate1@test.com", password=self.password)
        response = self.client.get(reverse('interview_finish', kwargs={'session_id': self.session1.id}))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('interview_report', kwargs={'session_id': self.session1.id}))

    def test_api_finish_interview_returns_report_url(self):
        """AJAX API finish call compiles report and returns report_url."""
        self.client.login(email="candidate1@test.com", password=self.password)
        response = self.client.post(reverse('api_finish_interview', kwargs={'session_id': self.session1.id}))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn(f"/interview/{self.session1.id}/report/", data['report_url'])

    def test_api_interview_tts_endpoint(self):
        """TTS endpoint returns audio/mpeg for Indian voice speech synthesis."""
        response = self.client.get(reverse('api_interview_tts'), {'text': 'Hello candidate! Welcome to DeviX.'})
        self.assertIn(response.status_code, [200, 503])
        if response.status_code == 200:
            self.assertEqual(response['Content-Type'], 'audio/mpeg')
            self.assertGreater(len(response.content), 0)

    def test_api_interview_tts_missing_text_bad_request(self):
        """TTS endpoint returns 400 Bad Request when text parameter is empty."""
        response = self.client.get(reverse('api_interview_tts'))
        self.assertEqual(response.status_code, 400)


class DemoInterviewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.demo = DemoInterview.objects.create(
            title="Senior Backend Python Mock Interview",
            youtube_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            role_name="Senior Python Engineer",
            difficulty="Intermediate",
            duration_minutes=30,
            interviewer_name="Staff FAANG Interviewer",
            candidate_level="Senior",
            company_context="Top Cloud SaaS",
            description="Complete mock interview session.",
            key_takeaways=["Structure responses with STAR", "Analyze Big-O"],
            sample_questions=["Explain Python GIL", "Optimize Django ORM queries"],
            is_published=True
        )

    def test_youtube_video_id_extraction(self):
        self.assertEqual(self.demo.youtube_video_id, "dQw4w9WgXcQ")
        self.assertIn("https://www.youtube.com/embed/dQw4w9WgXcQ", self.demo.embed_url)
        self.assertIn("https://img.youtube.com/vi/dQw4w9WgXcQ/hqdefault.jpg", self.demo.thumbnail_url)

    def test_demo_interviews_list_view(self):
        res = self.client.get(reverse('demo_interviews_list'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Senior Backend Python Mock Interview")

    def test_demo_interview_detail_view(self):
        res = self.client.get(reverse('demo_interview_detail', kwargs={'pk': self.demo.pk}))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Structure responses with STAR")
        self.assertContains(res, "Explain Python GIL")


