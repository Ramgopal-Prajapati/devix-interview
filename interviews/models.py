from django.db import models
from django.conf import settings
import re
from django.utils.text import slugify
from question_bank.models import JobRole, Skill, Question


class InterviewConfiguration(models.Model):
    CATEGORY_CHOICES = [
        ('technical', 'Technical Interview'),
        ('non_technical', 'Non-Technical Interview'),
        ('mixed', 'Mixed / Comprehensive'),
    ]

    DIFFICULTY_CHOICES = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
    ]

    LANGUAGE_CHOICES = [
        ('en', 'English'),
        ('hi', 'Hindi'),
        ('hinglish', 'Hinglish (Bilingual)'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='interview_configs')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='technical')
    job_role = models.ForeignKey(JobRole, on_delete=models.CASCADE, related_name='configurations')
    skills = models.ManyToManyField(Skill, related_name='configurations')
    experience_level = models.CharField(max_length=20, default='fresher')
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='intermediate')
    language = models.CharField(max_length=20, choices=LANGUAGE_CHOICES, default='en')
    duration_minutes = models.PositiveIntegerField(default=30)
    project_details = models.TextField(blank=True, help_text="Summary of candidate's academic or industrial projects")
    target_company = models.CharField(max_length=150, blank=True, help_text="Target company or industry context")
    resume_file = models.FileField(upload_to='resumes/', blank=True, null=True)
    selected_resume = models.ForeignKey('resumes.Resume', on_delete=models.SET_NULL, null=True, blank=True, related_name='interview_configs')
    resume_text = models.TextField(blank=True, help_text="Extracted resume content used to tailor interview questions")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.email} - {self.job_role.name} ({self.difficulty})"


class InterviewSession(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('paused', 'Paused'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='interviews')
    configuration = models.ForeignKey(InterviewConfiguration, on_delete=models.CASCADE, related_name='sessions')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    current_question_index = models.PositiveIntegerField(default=0)
    start_time = models.DateTimeField(null=True, blank=True)
    end_time = models.DateTimeField(null=True, blank=True)
    total_score = models.FloatField(default=0.0)
    overall_band = models.CharField(max_length=50, blank=True)
    simulated_outcome = models.CharField(max_length=50, blank=True) # Practice Ready, Almost Ready, Keep Practicing
    is_adaptive = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Interview #{self.id} - {self.user.email} [{self.get_status_display()}]"

    @property
    def duration_display(self):
        if self.start_time and self.end_time:
            seconds = int((self.end_time - self.start_time).total_seconds())
            mins, secs = divmod(seconds, 60)
            return f"{mins}m {secs}s"
        return "N/A"


class InterviewSection(models.Model):
    SECTION_TYPES = [
        ('hr', 'HR and Introduction'),
        ('technical', 'Selected Technical Skills'),
        ('role_specific', 'Job-Role-Specific Knowledge'),
        ('projects', 'Projects and Practical Experience'),
        ('behavioral', 'General Knowledge and Behavioral'),
        ('practical', 'Practical Technical or Job-Task'),
    ]

    session = models.ForeignKey(InterviewSession, on_delete=models.CASCADE, related_name='sections')
    section_type = models.CharField(max_length=30, choices=SECTION_TYPES)
    name = models.CharField(max_length=150)
    order = models.PositiveIntegerField(default=1)
    question_count = models.PositiveIntegerField(default=0)
    score = models.FloatField(default=0.0)
    weight = models.FloatField(default=1.0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.session.id} - Sec {self.order}: {self.name}"


class InterviewQuestion(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('current', 'Current'),
        ('answered', 'Answered'),
        ('skipped', 'Skipped'),
    ]

    session = models.ForeignKey(InterviewSession, on_delete=models.CASCADE, related_name='questions')
    section = models.ForeignKey(InterviewSection, on_delete=models.CASCADE, related_name='questions')
    bank_question = models.ForeignKey(Question, null=True, blank=True, on_delete=models.SET_NULL, related_name='interview_instances')
    question_text = models.TextField()
    question_type = models.CharField(max_length=30, default='spoken')
    starter_code = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    expected_answer = models.TextField(blank=True)
    rubric_json = models.JSONField(default=dict, blank=True)
    selected_reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"Q{self.order} ({self.section.name}): {self.question_text[:50]}..."


class CandidateAnswer(models.Model):
    interview_question = models.OneToOneField(InterviewQuestion, on_delete=models.CASCADE, related_name='answer')
    answer_text = models.TextField()
    code_submission = models.TextField(blank=True)
    audio_url = models.CharField(max_length=500, blank=True)
    speech_confidence = models.FloatField(default=1.0)
    duration_seconds = models.PositiveIntegerField(default=0)
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Answer for Q#{self.interview_question.id}"


class AnswerEvaluation(models.Model):
    candidate_answer = models.OneToOneField(CandidateAnswer, on_delete=models.CASCADE, related_name='evaluation')
    score = models.FloatField(default=0.0) # 0 to 100
    technical_score = models.FloatField(default=0.0)
    communication_score = models.FloatField(default=0.0)
    problem_solving_score = models.FloatField(default=0.0)
    relevance_score = models.FloatField(default=0.0)
    correct_points = models.JSONField(default=list, blank=True)
    missing_concepts = models.JSONField(default=list, blank=True)
    incorrect_statements = models.JSONField(default=list, blank=True)
    improvement_suggestions = models.JSONField(default=list, blank=True)
    feedback = models.TextField()
    model_answer = models.TextField()
    follow_up_suggestion = models.TextField(blank=True)
    is_ai_generated = models.BooleanField(default=True)
    provider_used = models.CharField(max_length=50, default='RULE_BASED')
    evaluated_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Eval for Q#{self.candidate_answer.interview_question.id}: {self.score}/100"


class InterviewReport(models.Model):
    session = models.OneToOneField(InterviewSession, on_delete=models.CASCADE, related_name='report')
    overall_score = models.FloatField(default=0.0)
    performance_band = models.CharField(max_length=50, default='Needs Improvement')
    readiness_outcome = models.CharField(max_length=50, default='Keep Practicing') # Practice Ready, Almost Ready, Keep Practicing
    technical_accuracy = models.FloatField(default=0.0)
    communication_structure = models.FloatField(default=0.0)
    problem_solving = models.FloatField(default=0.0)
    questions_attempted = models.PositiveIntegerField(default=0)
    questions_skipped = models.PositiveIntegerField(default=0)
    duration_seconds = models.PositiveIntegerField(default=0)
    strongest_skills = models.JSONField(default=list, blank=True)
    weakest_skills = models.JSONField(default=list, blank=True)
    recommended_revision = models.JSONField(default=list, blank=True)
    recommended_courses = models.JSONField(default=list, blank=True)
    ai_summary = models.TextField(blank=True)
    next_interview_level = models.CharField(max_length=50, default='Intermediate')
    pdf_report_path = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Report for Interview #{self.session.id} - Score: {self.overall_score:.1f}%"


class DemoInterview(models.Model):
    DIFFICULTY_CHOICES = [
        ('Beginner', 'Beginner'),
        ('Intermediate', 'Intermediate'),
        ('Advanced', 'Advanced'),
    ]

    title = models.CharField(max_length=220)
    slug = models.SlugField(max_length=250, unique=True, blank=True)
    role = models.ForeignKey(JobRole, on_delete=models.SET_NULL, null=True, blank=True, related_name='demo_interviews')
    role_name = models.CharField(max_length=150, blank=True, help_text="e.g. Senior Python Engineer, React Frontend Lead, Product Manager")
    youtube_url = models.CharField(max_length=400, help_text="Full YouTube URL or short link (e.g. https://www.youtube.com/watch?v=... or https://youtu.be/...)")
    description = models.TextField()
    duration_minutes = models.PositiveIntegerField(default=25)
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='Intermediate')
    interviewer_name = models.CharField(max_length=120, default="DeviX AI / Senior Interviewer")
    candidate_level = models.CharField(max_length=100, default="Fresher / Mid-Level", help_text="e.g. Fresher, Mid-Level, Senior Tech Lead")
    company_context = models.CharField(max_length=120, default="Top Tech / Product Company", help_text="e.g. FAANG / Google Style, FinTech, High-Growth Startup")
    key_takeaways = models.JSONField(default=list, blank=True, help_text="List of key tips and learning points from this mock interview")
    sample_questions = models.JSONField(default=list, blank=True, help_text="List of questions asked in this demo video")
    thumbnail_override = models.ImageField(upload_to='demo_thumbnails/', blank=True, null=True, help_text="Optional custom thumbnail, otherwise YouTube HD thumbnail is used automatically")
    is_featured = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)
    views_count = models.PositiveIntegerField(default=0)
    order = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', '-created_at']
        verbose_name = 'Demo Interview'
        verbose_name_plural = 'Demo Interviews'

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title) or 'demo-interview'
            candidate_slug = base_slug
            counter = 1
            while DemoInterview.objects.filter(slug=candidate_slug).exclude(pk=self.pk).exists():
                candidate_slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = candidate_slug
        if not self.role_name and self.role:
            self.role_name = self.role.name
        super().save(*args, **kwargs)

    @property
    def youtube_video_id(self):
        """Extracts 11-character YouTube video ID from various URL formats."""
        url = self.youtube_url or ""
        patterns = [
            r'(?:v=|\/v\/|youtu\.be\/|\/embed\/|\/watch\?v=|\&v=)([a-zA-Z0-9_-]{11})',
            r'^([a-zA-Z0-9_-]{11})$'
        ]
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return ""

    @property
    def embed_url(self):
        vid_id = self.youtube_video_id
        if vid_id:
            return f"https://www.youtube.com/embed/{vid_id}?rel=0&modestbranding=1"
        return self.youtube_url

    @property
    def thumbnail_url(self):
        if self.thumbnail_override:
            return self.thumbnail_override.url
        vid_id = self.youtube_video_id
        if vid_id:
            return f"https://img.youtube.com/vi/{vid_id}/hqdefault.jpg"
        return "/static/images/hero_interview_session.jpg"

    def __str__(self):
        return f"{self.title} ({self.role_name or 'General'})"

