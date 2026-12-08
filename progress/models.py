from django.db import models
from django.conf import settings
from question_bank.models import Skill
from interviews.models import InterviewSession


class SkillPerformance(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='skill_performances')
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name='candidate_performances')
    interview_session = models.ForeignKey(InterviewSession, on_delete=models.CASCADE, related_name='skill_evaluations')
    score = models.FloatField(default=0.0) # 0 to 100
    questions_evaluated = models.PositiveIntegerField(default=1)
    strong_points = models.JSONField(default=list, blank=True)
    weak_points = models.JSONField(default=list, blank=True)
    evaluated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-evaluated_at']
        verbose_name = 'Skill Performance'
        verbose_name_plural = 'Skill Performances'

    def __str__(self):
        return f"{self.user.email} - {self.skill.name}: {self.score:.1f}%"
