from django.urls import path
from . import views

urlpatterns = [
    path('ads/click/<int:ad_id>/', views.ad_click_view, name='ad_click'),
    path('ads/api/<int:ad_id>/impression/', views.ad_impression_api_view, name='ad_impression_api'),
    path('ads/api/<int:ad_id>/dismiss/', views.ad_dismiss_api_view, name='ad_dismiss_api'),
]
