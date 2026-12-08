from django.urls import path
from . import views

urlpatterns = [
    path('quizzes/', views.quiz_list_view, name='quiz_list'),
    path('quizzes/<slug:slug>/take/', views.quiz_take_view, name='quiz_take'),
    path('quizzes/<slug:slug>/submit/', views.quiz_submit_api, name='quiz_submit_api'),
    path('quizzes/result/<int:attempt_id>/', views.quiz_result_view, name='quiz_result'),
]
