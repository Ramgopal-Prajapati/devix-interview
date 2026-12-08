from django.db import models
from django.utils import timezone
from django.conf import settings


class Advertisement(models.Model):
    DISPLAY_TYPES = [
        ('both', 'Popup Modal & Notification'),
        ('popup', 'Popup Modal Only'),
        ('notification', 'Notification Only'),
        ('banner', 'Top Announcement Banner'),
    ]

    BADGE_COLORS = [
        ('gold', 'Gold / Amber (#f59e0b)'),
        ('cyan', 'Cyan / Teal (#06b6d4)'),
        ('emerald', 'Emerald Green (#10b981)'),
        ('purple', 'Purple / Violet (#8b5cf6)'),
        ('danger', 'Red / Hot Offer (#ef4444)'),
    ]

    AUDIENCE_CHOICES = [
        ('all', 'All Users & Guests'),
        ('authenticated', 'Logged-in Candidates Only'),
        ('guests', 'Guests / Unregistered Only'),
    ]

    PAGE_TARGETS = [
        ('all', 'All Pages'),
        ('home', 'Home Page Only'),
        ('dashboard', 'Candidate Dashboard Only'),
        ('interview', 'Interview Section Only'),
        ('trainers', 'Trainers & Mentors Only'),
        ('resumes', 'Resume Builder Only'),
    ]

    title = models.CharField(max_length=220, help_text="Headline of the advertisement")
    subtitle = models.CharField(max_length=260, blank=True, help_text="Short engaging subtitle or offer catchphrase")
    content = models.TextField(help_text="Detailed advertisement description / offer terms")
    display_type = models.CharField(max_length=20, choices=DISPLAY_TYPES, default='both', help_text="Where and how this ad appears")
    badge_text = models.CharField(max_length=50, default='SPECIAL OFFER', help_text="e.g. SPONSORED, SPECIAL OFFER, 50% OFF, NEW")
    badge_color = models.CharField(max_length=20, choices=BADGE_COLORS, default='gold')
    image = models.ImageField(upload_to='ads_banners/', blank=True, null=True, help_text="Ad banner / poster image")
    image_url_fallback = models.CharField(max_length=500, blank=True, help_text="Optional direct image URL (Unsplash, CDN, etc.)")
    cta_text = models.CharField(max_length=60, default='Learn More', help_text="Call to action button label")
    cta_url = models.CharField(max_length=500, default='/courses/', help_text="Destination URL when user clicks the ad")
    open_in_new_tab = models.BooleanField(default=False, help_text="Open link in a new browser tab")
    target_audience = models.CharField(max_length=20, choices=AUDIENCE_CHOICES, default='all')
    page_target = models.CharField(max_length=30, choices=PAGE_TARGETS, default='all')
    is_active = models.BooleanField(default=True, help_text="Enable or pause this advertisement")
    priority = models.PositiveIntegerField(default=1, help_text="Higher priority ads are displayed first")
    show_once_per_session = models.BooleanField(default=True, help_text="Show once per user session to avoid continuous popups")
    popup_delay_seconds = models.PositiveIntegerField(default=2, help_text="Delay in seconds before popup appears")
    broadcast_to_notifications = models.BooleanField(default=True, help_text="Also broadcast notification into user notification center")
    notification_sent = models.BooleanField(default=False, help_text="Tracks whether notification was already broadcasted")
    start_date = models.DateTimeField(null=True, blank=True, help_text="Optional start schedule")
    end_date = models.DateTimeField(null=True, blank=True, help_text="Optional end schedule")
    impressions_count = models.PositiveIntegerField(default=0, help_text="Times this ad was rendered / viewed")
    clicks_count = models.PositiveIntegerField(default=0, help_text="Times the CTA button was clicked")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-priority', '-created_at']
        verbose_name = 'Advertisement'
        verbose_name_plural = 'Advertisements'

    def __str__(self):
        return f"[{self.get_display_type_display()}] {self.title} ({'Active' if self.is_active else 'Paused'})"

    @property
    def is_currently_active(self):
        if not self.is_active:
            return False
        now = timezone.now()
        if self.start_date and now < self.start_date:
            return False
        if self.end_date and now > self.end_date:
            return False
        return True

    @property
    def image_url(self):
        if self.image:
            return self.image.url
        if self.image_url_fallback:
            return self.image_url_fallback
        return ""

    @property
    def ctr(self):
        """Click-through rate percentage."""
        if self.impressions_count == 0:
            return 0.0
        return round((self.clicks_count / self.impressions_count) * 100, 1)

    @property
    def badge_hex(self):
        color_map = {
            'gold': '#f59e0b',
            'cyan': '#06b6d4',
            'emerald': '#10b981',
            'purple': '#8b5cf6',
            'danger': '#ef4444',
        }
        return color_map.get(self.badge_color, '#f59e0b')

    @property
    def badge_bg(self):
        bg_map = {
            'gold': 'rgba(245, 158, 11, 0.15)',
            'cyan': 'rgba(6, 182, 212, 0.15)',
            'emerald': 'rgba(16, 185, 129, 0.15)',
            'purple': 'rgba(139, 92, 246, 0.15)',
            'danger': 'rgba(239, 68, 68, 0.15)',
        }
        return bg_map.get(self.badge_color, 'rgba(245, 158, 11, 0.15)')

    def record_impression(self):
        self.impressions_count += 1
        self.save(update_fields=['impressions_count'])

    def record_click(self):
        self.clicks_count += 1
        self.save(update_fields=['clicks_count'])

    def broadcast_notification_to_users(self):
        """
        Creates an in-app notification in each registered user's notification center.
        """
        from notifications.models import Notification
        from django.contrib.auth import get_user_model
        User = get_user_model()

        users = User.objects.filter(is_active=True)
        notifications_to_create = []
        for u in users:
            notifications_to_create.append(
                Notification(
                    user=u,
                    title=f"📢 {self.badge_text}: {self.title}",
                    message=self.subtitle or self.content[:160],
                    notification_type='ad',
                    link=f"/ads/click/{self.id}/"
                )
            )
        if notifications_to_create:
            Notification.objects.bulk_create(notifications_to_create)
            self.notification_sent = True
            self.save(update_fields=['notification_sent'])
        return len(notifications_to_create)
