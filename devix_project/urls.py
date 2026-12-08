from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Django default admin
    path('django-admin/', admin.site.urls),

    # DeviX Platform Apps
    path('', include('core.urls')),
    path('', include('accounts.urls')),
    path('', include('dashboard.urls')),
    path('interview/', include('interviews.urls')),
    path('demo-interviews/', include('interviews.demo_urls')),
    path('', include('courses.urls')),
    path('', include('notifications.urls')),
    path('', include('mainadmin.urls')),
    path('', include('resumes.urls')),
    path('', include('quizzes.urls')),
    path('', include('trainers.urls')),
    path('', include('ads.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
