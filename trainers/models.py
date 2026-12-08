import re
from django.db import models
from django.conf import settings
from django.utils.text import slugify


class TrainerProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='trainer_profile'
    )
    full_name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    headline = models.CharField(
        max_length=240,
        help_text="e.g. Senior Staff Engineer @ Google | Python, Concurrency & System Design Mentor"
    )
    bio = models.TextField(help_text="Detailed instructor bio, industry credentials, and teaching philosophy")
    current_company = models.CharField(max_length=120, default="Top Tech / FAANG Company")
    current_role = models.CharField(max_length=120, default="Senior Technical Mentor")
    years_of_experience = models.PositiveIntegerField(default=5)
    expertise_areas = models.JSONField(
        default=list,
        blank=True,
        help_text="List of technical domains e.g. ['Python', 'System Design', 'React', 'DSA']"
    )
    avatar = models.ImageField(upload_to='trainer_avatars/', blank=True, null=True)
    avatar_url_fallback = models.CharField(max_length=400, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    linkedin_url = models.CharField(max_length=300, blank=True)
    github_url = models.CharField(max_length=300, blank=True)
    youtube_channel = models.CharField(max_length=300, blank=True)
    portfolio_website = models.CharField(max_length=300, blank=True)
    rating = models.FloatField(default=4.9)
    students_count = models.PositiveIntegerField(default=150)
    is_verified = models.BooleanField(default=True, help_text="Verified industry trainer badge")
    is_featured = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', '-rating', '-created_at']
        verbose_name = 'Trainer Profile'
        verbose_name_plural = 'Trainer Profiles'

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.full_name) or 'trainer'
            candidate = base_slug
            c = 1
            while TrainerProfile.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                candidate = f"{base_slug}-{c}"
                c += 1
            self.slug = candidate
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.full_name} ({self.current_company})"

    @property
    def profile_image_url(self):
        if self.avatar:
            return self.avatar.url
        if self.avatar_url_fallback:
            return self.avatar_url_fallback
        return "/static/images/devix_female_interviewer.jpg"


class TrainerDemoVideo(models.Model):
    trainer = models.ForeignKey(TrainerProfile, on_delete=models.CASCADE, related_name='demo_videos')
    title = models.CharField(max_length=220)
    youtube_url = models.CharField(max_length=400, help_text="Full YouTube URL or shortlink")
    description = models.TextField(blank=True)
    topic = models.CharField(max_length=120, default="Technical Architecture")
    duration_minutes = models.PositiveIntegerField(default=25)
    difficulty = models.CharField(max_length=30, default="Intermediate", choices=[
        ('Beginner', 'Beginner'),
        ('Intermediate', 'Intermediate'),
        ('Advanced', 'Advanced'),
    ])
    views_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Trainer Demo Video'
        verbose_name_plural = 'Trainer Demo Videos'

    def __str__(self):
        return f"{self.trainer.full_name} - {self.title}"

    @property
    def youtube_video_id(self):
        url = self.youtube_url or ""
        patterns = [
            r'(?:v=|\/v\/|youtu\.be\/|\/embed\/|\/watch\?v=|\&v=)([a-zA-Z0-9_-]{11})',
            r'^([a-zA-Z0-9_-]{11})$'
        ]
        for p in patterns:
            m = re.search(p, url)
            if m:
                return m.group(1)
        return ""

    @property
    def embed_url(self):
        vid_id = self.youtube_video_id
        if vid_id:
            return f"https://www.youtube.com/embed/{vid_id}?rel=0&modestbranding=1"
        return self.youtube_url

    @property
    def thumbnail_url(self):
        vid_id = self.youtube_video_id
        if vid_id:
            return f"https://img.youtube.com/vi/{vid_id}/hqdefault.jpg"
        return "/static/images/hero_interview_session.jpg"


class TrainerMaterial(models.Model):
    CATEGORY_CHOICES = [
        ('Cheat Sheet', 'Cheat Sheet'),
        ('Interview Guide', 'Interview Guide'),
        ('Practice Questions', 'Practice Questions'),
        ('Slide Deck', 'Slide Deck'),
        ('Code Templates', 'Code Templates'),
        ('Roadmap', 'Roadmap / Study Plan'),
    ]

    trainer = models.ForeignKey(TrainerProfile, on_delete=models.CASCADE, related_name='materials')
    title = models.CharField(max_length=220)
    description = models.TextField(help_text="Overview of topics and formulas included in this material")
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='Cheat Sheet')
    file = models.FileField(upload_to='trainer_materials/', blank=True, null=True)
    external_link = models.CharField(max_length=400, blank=True, help_text="Optional GitHub or Drive link")
    file_type = models.CharField(max_length=20, default="PDF", help_text="e.g. PDF, ZIP, PPTX")
    file_size_mb = models.FloatField(default=1.5)
    downloads_count = models.PositiveIntegerField(default=0)
    is_free = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Trainer Material'
        verbose_name_plural = 'Trainer Materials'

    def __str__(self):
        return f"{self.title} ({self.file_type}) - By {self.trainer.full_name}"


class TrainerInquiry(models.Model):
    trainer = models.ForeignKey(TrainerProfile, on_delete=models.CASCADE, related_name='inquiries')
    candidate_name = models.CharField(max_length=120)
    candidate_email = models.EmailField()
    candidate_phone = models.CharField(max_length=30, blank=True)
    target_role = models.CharField(max_length=120)
    message = models.TextField()
    preferred_date = models.CharField(max_length=60, blank=True)
    status = models.CharField(max_length=30, default='pending', choices=[
        ('pending', 'Pending Review'),
        ('contacted', 'Contacted / Scheduled'),
        ('completed', 'Completed'),
    ])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Trainer Inquiry'
        verbose_name_plural = 'Trainer Inquiries'

    def __str__(self):
        return f"Inquiry from {self.candidate_name} to {self.trainer.full_name}"
