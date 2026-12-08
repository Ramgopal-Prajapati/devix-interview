from django.urls import path
from . import views

urlpatterns = [
    path('resume-builder/', views.resume_builder_view, name='resume_builder'),
    path('resume-builder/<int:resume_id>/', views.resume_builder_view, name='resume_builder_edit'),
    path('resume-builder/<int:resume_id>/preview/', views.resume_preview_view, name='resume_preview'),
    path('resume-builder/<int:resume_id>/delete/', views.resume_delete_view, name='resume_delete'),
    path('resumes/', views.resume_list_view, name='resume_list'),

    # AI API Endpoints
    path('api/resumes/auto-generate/', views.api_ai_generate_full_resume_view, name='api_resume_auto_generate'),
    path('api/resumes/enhance-summary/', views.api_ai_enhance_summary_view, name='api_resume_enhance_summary'),
    path('api/resumes/enhance-bullet/', views.api_ai_enhance_bullet_view, name='api_resume_enhance_bullet'),
    path('api/resumes/suggest-skills/', views.api_ai_suggest_skills_view, name='api_resume_suggest_skills'),
    path('api/resumes/calculate-ats/', views.api_calculate_ats_view, name='api_resume_calculate_ats'),
    path('api/resumes/save/', views.api_save_resume_view, name='api_resume_save'),
]
