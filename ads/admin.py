from django.contrib import admin
from .models import Advertisement


@admin.register(Advertisement)
class AdvertisementAdmin(admin.ModelAdmin):
    list_display = ('title', 'display_type', 'badge_text', 'badge_color', 'target_audience', 'page_target', 'is_active', 'priority', 'impressions_count', 'clicks_count', 'ctr', 'created_at')
    list_filter = ('is_active', 'display_type', 'target_audience', 'page_target', 'badge_color')
    search_fields = ('title', 'subtitle', 'content', 'badge_text', 'cta_text', 'cta_url')
    actions = ['activate_ads', 'pause_ads', 'broadcast_notifications']

    @admin.action(description="Activate selected advertisements")
    def activate_ads(self, request, queryset):
        queryset.update(is_active=True)

    @admin.action(description="Pause selected advertisements")
    def pause_ads(self, request, queryset):
        queryset.update(is_active=False)

    @admin.action(description="Broadcast notification to all active candidates")
    def broadcast_notifications(self, request, queryset):
        count = 0
        for ad in queryset:
            count += ad.broadcast_notification_to_users()
        self.message_user(request, f"Successfully broadcasted notifications ({count} total dispatched).")
