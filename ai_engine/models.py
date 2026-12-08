from django.db import models
from django.conf import settings


class PlatformSetting(models.Model):
    key = models.CharField(max_length=100, unique=True)
    value = models.TextField(blank=True)
    description = models.CharField(max_length=255, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Platform Setting'
        verbose_name_plural = 'Platform Settings'

    def __str__(self):
        return f"{self.key} = {self.value}"

    @classmethod
    def get_setting(cls, key, default=""):
        obj = cls.objects.filter(key=key).first()
        return obj.value if obj else default

    @classmethod
    def set_setting(cls, key, value, description=""):
        obj, _ = cls.objects.update_or_create(
            key=key,
            defaults={'value': str(value), 'description': description}
        )
        return obj


class AIUsageLog(models.Model):
    STATUS_CHOICES = [
        ('SUCCESS', 'Success'),
        ('FALLBACK', 'Fallback to Rules'),
        ('ERROR', 'Error'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='ai_usage_logs')
    interview_session_id = models.PositiveIntegerField(null=True, blank=True)
    provider_name = models.CharField(max_length=50) # GEMINI, HUGGINGFACE, OLLAMA, RULE_BASED
    endpoint = models.CharField(max_length=100, blank=True)
    prompt_tokens = models.PositiveIntegerField(default=0)
    completion_tokens = models.PositiveIntegerField(default=0)
    latency_ms = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='SUCCESS')
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'AI Usage Log'
        verbose_name_plural = 'AI Usage Logs'

    def __str__(self):
        return f"[{self.provider_name}] {self.status} ({self.latency_ms}ms) at {self.created_at.strftime('%Y-%m-%d %H:%M')}"
