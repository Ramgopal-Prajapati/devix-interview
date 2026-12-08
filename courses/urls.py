from django.urls import path
from . import views

urlpatterns = [
    path('courses/', views.course_list_view, name='course_list'),
    path('courses/my-learning/', views.my_learning_view, name='my_learning'),
    path('courses/<slug:slug>/', views.course_detail_view, name='course_detail'),
    path('courses/<slug:slug>/enroll/', views.enroll_course_view, name='enroll_course'),
    path('courses/<slug:slug>/checkout/', views.course_checkout_view, name='course_checkout'),
    path('courses/<slug:slug>/lessons/<int:order>/', views.lesson_view, name='lesson_view'),
]
