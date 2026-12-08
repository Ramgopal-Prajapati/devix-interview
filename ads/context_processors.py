from django.utils import timezone
from django.db.models import Q
from .models import Advertisement


def devix_ads_context(request):
    """
    Context processor that supplies active popup ads, announcement banners,
    and notification ads to templates across the platform.
    """
    context = {
        'active_popup_ad': None,
        'active_banner_ad': None,
        'active_ad_notifications': [],
    }

    # Do not inject popups on admin portal, resume preview, or live voice room
    path = request.path or ''
    if path.startswith('/mainadmin/') or path.startswith('/django-admin/') or '/preview/' in path or path.startswith('/resume-builder/'):
        return context

    # Exclude during active live interview session room (e.g. /interview/12/)
    # But allow on /interview/ (setup page)
    if path.startswith('/interview/') and not path.endswith('/setup/') and not path == '/interview/':
        # Check if URL pattern looks like /interview/<number>/
        parts = [p for p in path.strip('/').split('/') if p]
        if len(parts) >= 2 and parts[0] == 'interview' and parts[1].isdigit():
            return context

    try:
        now = timezone.now()
        active_ads = Advertisement.objects.filter(is_active=True)
        active_ads = active_ads.filter(Q(start_date__isnull=True) | Q(start_date__lte=now))
        active_ads = active_ads.filter(Q(end_date__isnull=True) | Q(end_date__gte=now))

        # Filter by Target Audience
        if request.user.is_authenticated:
            active_ads = active_ads.filter(target_audience__in=['all', 'authenticated'])
        else:
            active_ads = active_ads.filter(target_audience__in=['all', 'guests'])

        # Determine page target tag
        current_page_target = 'other'
        if path == '/':
            current_page_target = 'home'
        elif '/dashboard' in path:
            current_page_target = 'dashboard'
        elif '/interview' in path:
            current_page_target = 'interview'
        elif '/trainers' in path:
            current_page_target = 'trainers'
        elif '/resume' in path:
            current_page_target = 'resumes'

        page_matched_ads = active_ads.filter(page_target__in=['all', current_page_target]).order_by('-priority', '-created_at')

        # Check dismissed ads in session
        dismissed_ids = request.session.get('devix_dismissed_ads', [])

        # 1. Popup Ad
        popup_candidates = page_matched_ads.filter(display_type__in=['both', 'popup'])
        for ad in popup_candidates:
            if ad.show_once_per_session and ad.id in dismissed_ids:
                continue
            context['active_popup_ad'] = ad
            break

        # 2. Announcement Banner Ad
        banner_ad = page_matched_ads.filter(display_type='banner').first()
        if banner_ad:
            if not (banner_ad.show_once_per_session and banner_ad.id in dismissed_ids):
                context['active_banner_ad'] = banner_ad

        # 3. Notification Ads (for header / notification center integration)
        notif_ads = active_ads.filter(display_type__in=['both', 'notification']).order_by('-priority', '-created_at')[:3]
        context['active_ad_notifications'] = notif_ads

    except Exception:
        # Prevent any ad database lookup from breaking page rendering
        pass

    return context
