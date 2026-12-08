import json
from django.shortcuts import get_object_or_404, redirect
from django.http import JsonResponse, HttpResponseRedirect
from django.views.decorators.http import require_POST, require_GET
from django.views.decorators.csrf import csrf_exempt
from .models import Advertisement


def ad_click_view(request, ad_id):
    """
    Tracks click event and safely redirects user to the Ad destination URL.
    """
    ad = get_object_or_404(Advertisement, id=ad_id)
    ad.record_click()

    # Track in user session that they clicked
    session_clicked = request.session.get('devix_clicked_ads', [])
    if ad_id not in session_clicked:
        session_clicked.append(ad_id)
        request.session['devix_clicked_ads'] = session_clicked

    from urllib.parse import urlparse

    dest_url = (ad.cta_url or '/').strip()
    parsed = urlparse(dest_url)
    is_safe_relative = dest_url.startswith('/') and not dest_url.startswith('//')
    is_safe_http = parsed.scheme in ('http', 'https') and bool(parsed.netloc)
    if not (is_safe_relative or is_safe_http):
        dest_url = '/'
    return HttpResponseRedirect(dest_url)


@require_POST
def ad_impression_api_view(request, ad_id):
    """
    AJAX endpoint called when ad is rendered as popup or banner.
    Increments impressions count.
    """
    try:
        ad = get_object_or_404(Advertisement, id=ad_id)
        ad.record_impression()
        return JsonResponse({'success': True, 'impressions': ad.impressions_count})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@require_POST
def ad_dismiss_api_view(request, ad_id):
    """
    AJAX endpoint called when user closes / dismisses the popup ad.
    Stores dismissed ad ID in user session to prevent re-opening during this session.
    """
    try:
        dismissed_list = request.session.get('devix_dismissed_ads', [])
        if ad_id not in dismissed_list:
            dismissed_list.append(ad_id)
            request.session['devix_dismissed_ads'] = dismissed_list
        return JsonResponse({'success': True, 'dismissed': dismissed_list})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)
