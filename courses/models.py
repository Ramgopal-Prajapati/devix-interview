from django.db import models
from django.conf import settings
from django.utils.text import slugify
from question_bank.models import Skill


class Course(models.Model):
    CATEGORY_CHOICES = [
        ('technical', 'Technical Skills'),
        ('non_technical', 'Business & Operations'),
        ('career_prep', 'Career & Interview Prep'),
    ]

    DIFFICULTY_CHOICES = [
        ('Beginner', 'Beginner'),
        ('Intermediate', 'Intermediate'),
        ('Advanced', 'Advanced'),
    ]

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField()
    instructor = models.CharField(max_length=150, default="DeviX Learning Team")
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default='technical')
    skills = models.ManyToManyField(Skill, related_name='courses', blank=True)
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='Beginner')
    thumbnail = models.ImageField(upload_to='course_thumbnails/', blank=True, null=True)
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)
    is_free = models.BooleanField(default=True)
    is_published = models.BooleanField(default=True)
    prerequisites = models.TextField(blank=True, default="Basic computer proficiency and desire to learn.")
    duration_hours = models.FloatField(default=3.5)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        pricing = "FREE" if self.is_free else f"${self.price}"
        return f"{self.title} ({pricing})"

    @property
    def total_lessons(self):
        return self.lessons.count()


class Lesson(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='lessons')
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, blank=True)
    order = models.PositiveIntegerField(default=1)
    content = models.TextField(help_text="Lesson reading notes and exercises")
    video_url = models.CharField(max_length=300, blank=True, help_text="Embed link or YouTube/Vimeo video ID")
    duration_minutes = models.PositiveIntegerField(default=15)
    is_preview = models.BooleanField(default=False, help_text="Accessible without purchase for paid courses")

    class Meta:
        ordering = ['order']
        unique_together = ('course', 'order')

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.course.title} - L{self.order}: {self.title}"


class CourseEnrollment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending Admin Assignment'),
        ('assigned', 'Assigned / Approved'),
        ('rejected', 'Not Assigned / Rejected'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='enrollments')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='enrollments')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    is_paid = models.BooleanField(default=False)
    request_notes = models.TextField(blank=True, help_text="Candidate purchase note, contact, or payment reference")
    assigned_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='assigned_enrollments')
    assigned_at = models.DateTimeField(null=True, blank=True)
    progress_percentage = models.FloatField(default=0.0)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('user', 'course')
        ordering = ['-enrolled_at']

    def __str__(self):
        return f"{self.user.email} -> {self.course.title}"

    def update_progress(self):
        total_lessons = self.course.lessons.count()
        if total_lessons == 0:
            self.progress_percentage = 100.0
            self.is_completed = True
        else:
            completed_count = self.lesson_progresses.filter(is_completed=True).count()
            self.progress_percentage = round((completed_count / total_lessons) * 100, 1)
            if self.progress_percentage >= 100.0:
                self.is_completed = True
        self.save()


class LessonProgress(models.Model):
    enrollment = models.ForeignKey(CourseEnrollment, on_delete=models.CASCADE, related_name='lesson_progresses')
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='progress_records')
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('enrollment', 'lesson')

    def __str__(self):
        status = "Done" if self.is_completed else "Pending"
        return f"{self.enrollment.user.email} - {self.lesson.title}: {status}"
