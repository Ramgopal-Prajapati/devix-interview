from django.urls import path
from . import views

urlpatterns = [
    path('', views.demo_interviews_list_view, name='demo_interviews_list'),
    path('<int:pk>/', views.demo_interview_detail_view, name='demo_interview_detail'),
    path('<slug:slug>/', views.demo_interview_detail_view, name='demo_interview_detail_slug'),
]
