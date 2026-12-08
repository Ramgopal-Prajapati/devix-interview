from notifications.models import Notification
from ai_engine.models import PlatformSetting

def devix_global_context(request):
    """
    Context processor providing global variables to all templates:
    - DeviX brand metadata
    - User unread notifications count
    - Active AI provider name
    """
    try:
        active_provider = PlatformSetting.get_setting('ACTIVE_AI_PROVIDER', 'RULE_BASED')
    except Exception:
        active_provider = 'RULE_BASED'

    context = {
        'PLATFORM_NAME': 'DeviX Interview Platform',
        'PLATFORM_TAGLINE': 'Prepare for Your Career. Start Today.',
        'AI_NAME': 'DeviX',
        'unread_notifications_count': 0,
        'user_profile': None,
        'active_ai_provider': active_provider,
    }

    if request.user.is_authenticated:
        try:
            context['unread_notifications_count'] = Notification.objects.filter(
                user=request.user, is_read=False
            ).count()
        except Exception:
            context['unread_notifications_count'] = 0

        try:
            context['user_profile'] = getattr(request.user, 'profile', None)
        except Exception:
            context['user_profile'] = None

    return context
