from django.db import models
from django.conf import settings


class AuditLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs'
    )
    action = models.CharField(max_length=120)
    target_model = models.CharField(max_length=100, blank=True)
    target_id = models.CharField(max_length=100, blank=True)
    details_json = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Audit Log'
        verbose_name_plural = 'Audit Logs'

    def __str__(self):
        actor = self.user.email if self.user else "System"
        return f"[{self.action}] by {actor} at {self.created_at.strftime('%Y-%m-%d %H:%M')}"

    @classmethod
    def log_action(cls, action, user=None, target_model="", target_id="", details=None, ip_address=None):
        return cls.objects.create(
            user=user if (user and user.is_authenticated) else None,
            action=action,
            target_model=target_model,
            target_id=str(target_id),
            details_json=details or {},
            ip_address=ip_address
        )
