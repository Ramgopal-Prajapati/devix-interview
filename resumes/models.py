from django.db import models
from django.conf import settings
from django.utils.text import slugify


class Resume(models.Model):
    TEMPLATE_CHOICES = [
        ('modern', 'Modern Tech (Clean Single-Column)'),
        ('executive', 'Executive Elite (Classic Corporate)'),
        ('creative', 'Creative Tech Split (Two-Column Sleek)'),
        ('minimalist', 'Silicon Valley Minimalist (High Impact)'),
    ]

    COLOR_CHOICES = [
        ('cyan', 'DeviX Cyan (#06b6d4)'),
        ('blue', 'Sapphire Blue (#2563eb)'),
        ('emerald', 'Emerald Green (#059669)'),
        ('purple', 'Royal Purple (#7c3aed)'),
        ('slate', 'Obsidian Slate (#334155)'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='resumes', null=True, blank=True)
    title = models.CharField(max_length=200, default="Software Engineer Resume")
    slug = models.SlugField(max_length=220, blank=True)
    target_role = models.CharField(max_length=150, default="Full Stack Software Engineer")
    template_choice = models.CharField(max_length=30, choices=TEMPLATE_CHOICES, default='modern')
    color_theme = models.CharField(max_length=20, choices=COLOR_CHOICES, default='cyan')

    # Personal Contact Information
    full_name = models.CharField(max_length=150, blank=True)
    job_title = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    location = models.CharField(max_length=150, blank=True)
    linkedin_url = models.CharField(max_length=250, blank=True)
    github_url = models.CharField(max_length=250, blank=True)
    portfolio_url = models.CharField(max_length=250, blank=True)

    # Core Content
    summary = models.TextField(blank=True, help_text="Executive summary / professional bio")
    experiences = models.JSONField(default=list, blank=True, help_text="List of employment history objects")
    educations = models.JSONField(default=list, blank=True, help_text="List of degree / school objects")
    skills = models.JSONField(default=dict, blank=True, help_text="Skills categorized into technical, tools, soft")
    projects = models.JSONField(default=list, blank=True, help_text="Key technical projects with impact metrics")
    certifications = models.JSONField(default=list, blank=True, help_text="Licenses and certifications")

    # ATS Optimization Analytics
    ats_score = models.PositiveIntegerField(default=75, help_text="Calculated ATS compatibility score (0-100)")
    ats_feedback = models.JSONField(default=list, blank=True, help_text="Actionable suggestions to improve ATS parse score")

    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title) or 'resume'
            self.slug = f"{base_slug}-{slugify(self.full_name or 'candidate')}"
        super().save(*args, **kwargs)

    def __str__(self):
        owner = self.user.email if self.user else "Anonymous"
        return f"{self.title} - {self.full_name} ({owner})"
