from django.db import models
from django.conf import settings
from django.utils.text import slugify


class QuizCategory(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True)
    icon_class = models.CharField(max_length=80, default="fa-solid fa-code", help_text="Font Awesome icon class")
    color_hex = models.CharField(max_length=20, default="#06b6d4")
    order = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'Quiz Category'
        verbose_name_plural = 'Quiz Categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    @property
    def total_quizzes(self):
        return self.quizzes.filter(is_published=True).count()


class Quiz(models.Model):
    DIFFICULTY_CHOICES = [
        ('Beginner', 'Beginner'),
        ('Intermediate', 'Intermediate'),
        ('Advanced', 'Advanced'),
    ]

    category = models.ForeignKey(QuizCategory, on_delete=models.CASCADE, related_name='quizzes')
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, blank=True)
    description = models.TextField()
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='Intermediate')
    time_limit_minutes = models.PositiveIntegerField(default=10, help_text="Time allowed in minutes")
    passing_percentage = models.PositiveIntegerField(default=70, help_text="Minimum score % to pass")
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['category__order', 'id']
        verbose_name = 'Quiz'
        verbose_name_plural = 'Quizzes'

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title) or 'quiz'
            candidate = base_slug
            c = 1
            while Quiz.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                candidate = f"{base_slug}-{c}"
                c += 1
            self.slug = candidate
        super().save(*args, **kwargs)

    def __str__(self):
        return f"[{self.category.name}] {self.title} ({self.difficulty})"

    @property
    def total_questions(self):
        return self.questions.count()


class QuizQuestion(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    question_text = models.TextField()
    code_snippet = models.TextField(blank=True, help_text="Optional syntax/code snippet for question")
    explanation = models.TextField(help_text="In-depth conceptual explanation displayed in results review")
    order = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f"{self.quiz.title} - Q{self.order}: {self.question_text[:50]}"


class QuizChoice(models.Model):
    question = models.ForeignKey(QuizQuestion, on_delete=models.CASCADE, related_name='choices')
    choice_text = models.CharField(max_length=400)
    is_correct = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        mark = "✓" if self.is_correct else "✗"
        return f"[{mark}] {self.choice_text[:40]}"


class QuizAttempt(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='quiz_attempts')
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='attempts')
    score = models.PositiveIntegerField(default=0)
    total_questions = models.PositiveIntegerField(default=0)
    percentage = models.FloatField(default=0.0)
    is_passed = models.BooleanField(default=False)
    time_spent_seconds = models.PositiveIntegerField(default=0)
    answers_data = models.JSONField(default=dict, blank=True, help_text="Mapping of question_id to selected choice_id")
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-completed_at']

    def __str__(self):
        return f"{self.user.email} - {self.quiz.title}: {self.percentage:.1f}% ({'Passed' if self.is_passed else 'Failed'})"
