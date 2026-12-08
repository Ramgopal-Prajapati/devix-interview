from django.urls import path
from . import views

urlpatterns = [
    path('setup/', views.interview_setup_view, name='interview_setup'),
    path('<int:session_id>/', views.interview_room_view, name='interview_room'),
    path('<int:session_id>/complete/', views.finish_interview_view, name='interview_complete'),
    path('<int:session_id>/finish/', views.finish_interview_view, name='interview_finish'),
    path('<int:session_id>/report/', views.interview_report_view, name='interview_report'),
    path('<int:session_id>/pdf/', views.interview_download_pdf, name='interview_download_pdf'),
    path('history/', views.interview_history_view, name='interview_history'),
    path('<int:session_id>/delete/', views.interview_delete_view, name='interview_delete'),

    # REST APIs for voice session interaction
    path('api/<int:session_id>/question/', views.api_interview_question_detail, name='api_interview_question'),
    path('api/<int:session_id>/submit/', views.api_submit_answer, name='api_submit_answer'),
    path('api/<int:session_id>/answer/', views.api_submit_answer, name='api_answer'),
    path('api/<int:session_id>/skip/', views.api_skip_question, name='api_skip_question'),
    path('api/<int:session_id>/finish/', views.api_finish_interview, name='api_finish_interview'),
    path('api/tts/', views.api_interview_tts, name='api_interview_tts'),
]
