from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
import json

from quizzes.models import QuizCategory, Quiz, QuizQuestion, QuizChoice, QuizAttempt

User = get_user_model()


class QuizSystemTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email='quizuser@example.com',
            password='testpassword123',
            full_name='Quiz Tester'
        )

        self.category = QuizCategory.objects.create(
            name='Test Python Category',
            slug='test-python',
            icon_class='fa-brands fa-python',
            color_hex='#38bdf8'
        )

        self.quiz = Quiz.objects.create(
            category=self.category,
            title='Python Fundamentals Test',
            slug='python-fundamentals-test',
            description='Test of basic Python data structures.',
            difficulty='Intermediate',
            time_limit_minutes=10,
            passing_percentage=60
        )

        self.q1 = QuizQuestion.objects.create(
            quiz=self.quiz,
            question_text='What is the output of len([1, 2, 3])?',
            explanation='A list with 3 elements has length 3.',
            order=1
        )
        self.c1_correct = QuizChoice.objects.create(question=self.q1, choice_text='3', is_correct=True, order=1)
        self.c1_wrong = QuizChoice.objects.create(question=self.q1, choice_text='2', is_correct=False, order=2)

        self.q2 = QuizQuestion.objects.create(
            quiz=self.quiz,
            question_text='Are Python tuples mutable?',
            explanation='Tuples in Python are immutable sequences.',
            order=2
        )
        self.c2_correct = QuizChoice.objects.create(question=self.q2, choice_text='No, they are immutable', is_correct=True, order=1)
        self.c2_wrong = QuizChoice.objects.create(question=self.q2, choice_text='Yes, they are mutable', is_correct=False, order=2)

    def test_quiz_list_view(self):
        res = self.client.get(reverse('quiz_list'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Python Fundamentals Test')

    def test_quiz_take_view_requires_login(self):
        url = reverse('quiz_take', kwargs={'slug': self.quiz.slug})
        res = self.client.get(url)
        self.assertEqual(res.status_code, 302)  # redirects to login

        self.client.login(email='quizuser@example.com', password='testpassword123')
        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Python Fundamentals Test')

    def test_quiz_submit_api_and_scoring(self):
        self.client.login(email='quizuser@example.com', password='testpassword123')
        url = reverse('quiz_submit_api', kwargs={'slug': self.quiz.slug})
        
        # User answers Q1 correctly, Q2 incorrectly -> 50% score (< 60% passing target)
        payload = {
            'answers': {
                str(self.q1.id): self.c1_correct.id,
                str(self.q2.id): self.c2_wrong.id,
            },
            'time_spent_seconds': 45
        }
        res = self.client.post(url, data=json.dumps(payload), content_type='application/json')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get('success'))
        self.assertEqual(data.get('score'), 1)
        self.assertEqual(data.get('total'), 2)
        self.assertEqual(data.get('percentage'), 50.0)
        self.assertFalse(data.get('is_passed'))

        attempt_id = data.get('attempt_id')
        self.assertTrue(QuizAttempt.objects.filter(pk=attempt_id).exists())

        # Check result view
        res_view = self.client.get(reverse('quiz_result', kwargs={'attempt_id': attempt_id}))
        self.assertEqual(res_view.status_code, 200)
        self.assertContains(res_view, 'A list with 3 elements has length 3.')
