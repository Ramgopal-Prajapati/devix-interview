from django.db import models


class ContactMessage(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Message from {self.name} ({self.email})"


class PlatformTestimonial(models.Model):
    name = models.CharField(max_length=120)
    role_or_title = models.CharField(max_length=150)
    company_or_college = models.CharField(max_length=150)
    content = models.TextField()
    rating = models.PositiveSmallIntegerField(default=5)
    avatar_url = models.CharField(max_length=300, blank=True)
    is_featured = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Testimonial by {self.name} - {self.company_or_college}"
