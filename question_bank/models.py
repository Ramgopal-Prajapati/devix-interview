from django.db import models
from django.conf import settings
from django.utils.text import slugify


class JobRole(models.Model):
    CATEGORY_CHOICES = [
        ('technical', 'Technical'),
        ('non_technical', 'Non-Technical'),
        ('mixed', 'Mixed'),
    ]

    name = models.CharField(max_length=150, unique=True)
    slug = models.SlugField(max_length=160, unique=True, blank=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='technical')
    department = models.CharField(max_length=120, default='Software & Web Engineering', blank=True)
    description = models.TextField(blank=True)
    icon_class = models.CharField(max_length=60, default='fa-solid fa-briefcase', help_text="Font Awesome icon class")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Job Role'
        verbose_name_plural = 'Job Roles'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.get_category_display()})"


class Skill(models.Model):
    CATEGORY_CHOICES = [
        ('technical', 'Technical Skill'),
        ('non_technical', 'Non-Technical / Functional'),
        ('soft_skill', 'Soft Skill & Behavioral'),
    ]

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='technical')
    department = models.CharField(max_length=120, default='General', blank=True)
    description = models.TextField(blank=True)
    roles = models.ManyToManyField(JobRole, related_name='skills', blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Skill'
        verbose_name_plural = 'Skills'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class UserSkill(models.Model):
    PROFICIENCY_CHOICES = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='user_skills')
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name='user_proficiencies')
    proficiency_level = models.CharField(max_length=20, choices=PROFICIENCY_CHOICES, default='beginner')
    interviews_practiced_count = models.PositiveIntegerField(default=0)
    average_score = models.FloatField(default=0.0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'skill')
        verbose_name = 'User Skill'
        verbose_name_plural = 'User Skills'

    def __str__(self):
        return f"{self.user.email} - {self.skill.name} ({self.proficiency_level})"


class Question(models.Model):
    SECTION_CHOICES = [
        ('hr', 'HR and Introduction'),
        ('technical', 'Selected Technical Skills'),
        ('role_specific', 'Job-Role-Specific Knowledge'),
        ('projects', 'Projects and Practical Experience'),
        ('behavioral', 'General Knowledge and Behavioral'),
        ('practical', 'Practical Technical or Job-Task'),
    ]

    DIFFICULTY_CHOICES = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
    ]

    QUESTION_TYPE_CHOICES = [
        ('spoken', 'Spoken Response'),
        ('coding', 'Live Coding Task'),
        ('practical_task', 'Practical Scenario Task'),
        ('short_answer', 'Short Answer'),
    ]

    section_type = models.CharField(max_length=30, choices=SECTION_CHOICES, default='technical')
    job_role = models.ForeignKey(JobRole, on_delete=models.SET_NULL, null=True, blank=True, related_name='questions')
    skills = models.ManyToManyField(Skill, through='QuestionSkill', related_name='questions', blank=True)
    question_text = models.TextField()
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='intermediate')
    question_type = models.CharField(max_length=30, choices=QUESTION_TYPE_CHOICES, default='spoken')
    starter_code = models.TextField(blank=True, help_text="Template code for coding questions")
    expected_answer = models.TextField(help_text="Reference answer and key concepts to cover")
    rubric_json = models.JSONField(default=dict, blank=True, help_text="Rubric grading criteria & points")
    is_active = models.BooleanField(default=True)
    is_revision = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['section_type', 'difficulty', 'id']
        verbose_name = 'Question'
        verbose_name_plural = 'Questions'

    def __str__(self):
        role_label = self.job_role.name if self.job_role else "General"
        return f"[{self.get_section_type_display()}] {role_label} - {self.question_text[:60]}..."


class QuestionSkill(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE)
    is_primary = models.BooleanField(default=True)

    class Meta:
        unique_together = ('question', 'skill')
        verbose_name = 'Question Skill'
        verbose_name_plural = 'Question Skills'

    def __str__(self):
        return f"{self.question.id} -> {self.skill.name}"
