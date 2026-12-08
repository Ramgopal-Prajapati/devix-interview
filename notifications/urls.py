from django.urls import path
from . import views

urlpatterns = [
    path('notifications/', views.notifications_list_view, name='notifications_list'),
    path('notifications/<int:notif_id>/read/', views.mark_notification_read_view, name='mark_notification_read'),
]
