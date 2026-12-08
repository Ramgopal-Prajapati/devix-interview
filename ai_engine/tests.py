from django.test import TestCase
from django.contrib.auth import get_user_model
from question_bank.models import JobRole, Skill, Question, QuestionSkill
from interviews.models import (
    InterviewSession, InterviewConfiguration, InterviewSection,
    InterviewQuestion, CandidateAnswer, AnswerEvaluation
)
from ai_engine.providers import RuleBasedFallbackProvider
from ai_engine.adaptive import AdaptiveInterviewEngine

User = get_user_model()


class AdaptiveAndVoiceIntelligenceTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='candidate@test.com',
            password='testpassword123',
            full_name='Aarav Sharma'
        )

        self.role_ai = JobRole.objects.create(name='AI Engineer', category='technical')
        self.role_qa = JobRole.objects.create(name='QA Automation Engineer', category='technical')

        self.skill_python = Skill.objects.create(name='Python', category='backend')
        self.skill_pytorch = Skill.objects.create(name='PyTorch', category='ai_ml')
        self.skill_selenium = Skill.objects.create(name='Selenium', category='testing')

        # Create Question 1 for AI Engineer
        self.q_mastered = Question.objects.create(
            section_type='technical',
            job_role=self.role_ai,
            difficulty='intermediate',
            question_type='spoken',
            question_text='How does backpropagation compute gradients in deep neural networks?',
            expected_answer='Applies chain rule of calculus backwards through layers to compute partial derivatives.',
            rubric_json={'chain_rule': 50, 'gradient_descent': 50},
            is_active=True
        )
        QuestionSkill.objects.create(question=self.q_mastered, skill=self.skill_pytorch)

        # Create Question 2 for AI Engineer
        self.q_fresh = Question.objects.create(
            section_type='technical',
            job_role=self.role_ai,
            difficulty='intermediate',
            question_type='spoken',
            question_text='Explain how transformer self-attention mechanisms operate with query key and value matrices.',
            expected_answer='Computes dot product of query and key, scales, applies softmax, and multiplies by value.',
            rubric_json={'attention_formula': 50, 'qkv_vectors': 50},
            is_active=True
        )
        QuestionSkill.objects.create(question=self.q_fresh, skill=self.skill_pytorch)

    def test_dont_know_answer_detection(self):
        """Test that RuleBasedFallbackProvider handles 'no idea / don't know' with empathy and model answer."""
        provider = RuleBasedFallbackProvider()

        test_phrases = [
            "I have no idea about this",
            "Sorry don't know the answer",
            "I have no idea",
            "Not sure about this topic",
            "Can we please skip this question"
        ]

        for phrase in test_phrases:
            res = provider.evaluate_answer(
                question_text=self.q_mastered.question_text,
                candidate_answer=phrase,
                expected_answer=self.q_mastered.expected_answer,
                rubric_json=self.q_mastered.rubric_json
            )
            self.assertTrue(res.get('is_dont_know'), f"Failed to detect dont know for: {phrase}")
            self.assertIn("Not an issue at all!", res.get('feedback', ''))
            self.assertEqual(res.get('score'), 15.0)
            self.assertEqual(res.get('model_answer'), self.q_mastered.expected_answer)

    def test_adaptive_history_mastered_question_exclusion(self):
        """
        Test that when a candidate answers a question with score >= 75% in a previous session,
        it is marked as mastered and strictly excluded from future sessions.
        """
        # Session 1: Candidate takes interview and scores 88% on q_mastered
        config1 = InterviewConfiguration.objects.create(
            user=self.user,
            job_role=self.role_ai,
            difficulty='intermediate',
            duration_minutes=15
        )
        config1.skills.add(self.skill_pytorch)

        session1 = InterviewSession.objects.create(
            user=self.user,
            configuration=config1,
            status='completed',
            total_score=88.0
        )
        sec1 = InterviewSection.objects.create(
            session=session1,
            section_type='technical',
            name='Technical Skills',
            order=1,
            question_count=1
        )
        iq1 = InterviewQuestion.objects.create(
            session=session1,
            section=sec1,
            bank_question=self.q_mastered,
            question_text=self.q_mastered.question_text,
            order=1,
            status='answered'
        )
        ca1 = CandidateAnswer.objects.create(
            interview_question=iq1,
            answer_text='Backpropagation uses the chain rule of calculus to propagate gradients backwards from output to input.'
        )
        AnswerEvaluation.objects.create(
            candidate_answer=ca1,
            score=88.0,
            feedback='Great explanation of the chain rule!'
        )

        # Analyze history
        history = AdaptiveInterviewEngine.analyze_candidate_history(self.user, self.role_ai, [self.skill_pytorch])
        self.assertIn(self.q_mastered.id, history['mastered_ids'])

        # Session 2: Candidate starts new session
        config2 = InterviewConfiguration.objects.create(
            user=self.user,
            job_role=self.role_ai,
            difficulty='intermediate',
            duration_minutes=15
        )
        config2.skills.add(self.skill_pytorch)

        session2 = InterviewSession.objects.create(
            user=self.user,
            configuration=config2,
            status='in_progress'
        )

        AdaptiveInterviewEngine.generate_interview_plan(session2)

        # Verify that q_mastered is NEVER in session 2!
        session2_bank_ids = list(session2.questions.values_list('bank_question_id', flat=True))
        self.assertNotIn(self.q_mastered.id, session2_bank_ids)

    def test_strict_four_stage_pipeline_and_tech_stack_scoping(self):
        """
        Test that interviews strictly follow the 4-phase format:
        1. HR & Introduction
        2. Technical Evaluation (strictly scoped to selected skills)
        3. Projects & Architecture
        4. Behavioral Scenarios
        And that technical questions strictly match selected skills!
        """
        config = InterviewConfiguration.objects.create(
            user=self.user,
            job_role=self.role_ai,
            difficulty='intermediate',
            duration_minutes=15
        )
        config.skills.add(self.skill_pytorch)

        session = InterviewSession.objects.create(
            user=self.user,
            configuration=config,
            status='in_progress'
        )

        questions = AdaptiveInterviewEngine.generate_interview_plan(session)
        section_types = [q.section.section_type for q in questions]

        # Verify exact sequence
        # For 15 min: 1 HR, 2 Technical, 1 Projects, 1 Behavioral
        self.assertEqual(section_types[0], 'hr', "Stage 1 must be HR & Introduction")
        self.assertEqual(section_types[1], 'technical', "Stage 2 must be Technical Round")
        self.assertEqual(section_types[2], 'technical', "Stage 2 must be Technical Round")
        self.assertEqual(section_types[3], 'projects', "Stage 3 must be Projects")
        self.assertEqual(section_types[4], 'behavioral', "Stage 4 must be Behavioral")

        # Verify all technical questions are strictly scoped to PyTorch
        tech_questions = [q for q in questions if q.section.section_type == 'technical']
        for tq in tech_questions:
            tq_skills = list(tq.bank_question.skills.values_list('name', flat=True)) if tq.bank_question else []
            self.assertIn('PyTorch', tq_skills, f"Technical question must belong to PyTorch, got {tq_skills}")

    def test_voice_tts_endpoint_returns_valid_audio(self):
        """Test that /interview/api/tts/ generates and returns playable audio/mpeg stream."""
        from unittest.mock import patch
        self.client.force_login(self.user)
        with patch('interviews.views.synthesize_edge_tts', return_value=b'ID3' + b'\x00' * 600):
            response = self.client.get('/interview/api/tts/', {'text': 'Hello candidate! Welcome to DeviX live interview round.', 'voice': 'ananya'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'audio/mpeg')
        self.assertGreater(len(response.content), 500)

    def test_non_technical_role_skills_and_resume_scoping(self):
        """Ensure non-technical role + selected skills + resume context generate non-tech resume-aware questions."""
        role_acc = JobRole.objects.create(
            name='Accountant',
            category='non_technical',
            department='Finance, Accounting & Banking'
        )
        skill_tally = Skill.objects.create(name='Tally and accounting', category='non_technical')
        skill_gst = Skill.objects.create(name='GST fundamentals', category='non_technical')
        role_acc.skills.add(skill_tally, skill_gst)

        config = InterviewConfiguration.objects.create(
            user=self.user,
            category='non_technical',
            job_role=role_acc,
            difficulty='intermediate',
            duration_minutes=15,
            resume_text='Led Monthly GST GSTR-3B Return Automation Project and Tally Ledger Reconciliation for 45 retail vendors.'
        )
        config.skills.add(skill_tally, skill_gst)
        session = InterviewSession.objects.create(user=self.user, configuration=config, status='in_progress')

        questions = AdaptiveInterviewEngine.generate_interview_plan(session)
        self.assertEqual(len(questions), 5)

        project_q = [q for q in questions if q.section.section_type == 'projects'][0]
        self.assertIn('GSTR-3B', project_q.question_text)

        for q in questions:
            self.assertNotEqual(q.question_type, 'coding')
            self.assertNotIn('microservices', q.question_text.lower())

    def test_interview_room_locks_voice_during_running_interview(self):
        """Verify voice changing buttons and modal are absent inside the live interview room."""
        config = InterviewConfiguration.objects.create(
            user=self.user,
            job_role=self.role_ai,
            difficulty='intermediate',
            duration_minutes=15
        )
        config.skills.add(self.skill_pytorch)
        session = InterviewSession.objects.create(user=self.user, configuration=config, status='in_progress')
        AdaptiveInterviewEngine.generate_interview_plan(session)

        self.client.force_login(self.user)
        res = self.client.get(f'/interview/{session.id}/')
        self.assertEqual(res.status_code, 200)
        html = res.content.decode('utf-8')
        self.assertNotIn('id="voiceSettingsModal"', html)
        self.assertNotIn('id="openVoiceModalBtn"', html)
        self.assertNotIn('id="dockVoiceBtn"', html)

    def test_gemini_model_upgrade_and_mocked_plan_generation(self):
        """Verify legacy model strings normalize cleanly and Gemini plan maps role/skills/resume."""
        from unittest.mock import patch
        from ai_engine.gemini_client import normalize_gemini_model
        from ai_engine.models import PlatformSetting

        self.assertEqual(normalize_gemini_model('gemini-1.5-flash'), 'gemini-3.8-flash')
        PlatformSetting.set_setting('GEMINI_API_KEY', 'AIzaFakeTestKey12345678901234567890')
        PlatformSetting.set_setting('ACTIVE_AI_PROVIDER', 'GEMINI')

        mock_plan = {
            'hr': [{'question_text': 'Tell me about your background targeting AI Engineer.', 'question_type': 'spoken', 'expected_answer': 'Clear bio.'}],
            'technical': [
                {'question_text': 'How does PyTorch autograd track tensor operations?', 'question_type': 'spoken', 'expected_answer': 'Dynamic DAG.'},
                {'question_text': 'Write a Python generator to batch tensor samples.', 'question_type': 'coding', 'starter_code': 'def batch_gen(data, size):\n    pass', 'expected_answer': 'Yield slices.'},
            ],
            'projects': [{'question_text': 'In your DeviX Resume project on RAG search, how did you chunk documents?', 'question_type': 'spoken', 'expected_answer': 'Overlapping chunks.'}],
            'behavioral': [{'question_text': 'Describe a deadline conflict you resolved.', 'question_type': 'spoken', 'expected_answer': 'STAR answer.'}],
        }

        config = InterviewConfiguration.objects.create(
            user=self.user,
            job_role=self.role_ai,
            difficulty='intermediate',
            duration_minutes=15,
            resume_text='Built a RAG search assistant with PyTorch and Python.'
        )
        config.skills.add(self.skill_pytorch, self.skill_python)
        session = InterviewSession.objects.create(user=self.user, configuration=config, status='in_progress')

        with patch('ai_engine.adaptive.call_gemini_json', return_value=(mock_plan, 'gemini-3.8-flash', 120)):
            qs = AdaptiveInterviewEngine.generate_interview_plan(session)

        self.assertEqual(len(qs), 5)
        self.assertIn('PyTorch autograd', qs[1].question_text)
        self.assertEqual(qs[2].question_type, 'coding')
        self.assertIn('RAG search', qs[3].question_text)


