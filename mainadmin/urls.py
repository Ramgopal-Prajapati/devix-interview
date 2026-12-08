from django.urls import path
from . import views

urlpatterns = [
    path('mainadmin/', views.mainadmin_dashboard, name='mainadmin_dashboard'),
    path('mainadmin/login/', views.admin_login_view, name='mainadmin_login'),
    path('mainadmin/logout/', views.admin_logout_view, name='mainadmin_logout'),
    path('mainadmin/users/', views.admin_users_view, name='mainadmin_users'),
    path('mainadmin/interviews/', views.admin_interviews_view, name='mainadmin_interviews'),
    path('mainadmin/questions/', views.admin_questions_view, name='mainadmin_questions'),
    path('mainadmin/questions/create/', views.admin_question_create_view, name='mainadmin_question_create'),
    path('mainadmin/roles/', views.admin_roles_view, name='mainadmin_roles'),
    path('mainadmin/skills/', views.admin_skills_view, name='mainadmin_skills'),
    path('mainadmin/courses/', views.admin_courses_view, name='mainadmin_courses'),
    path('mainadmin/course-requests/', views.admin_course_requests_view, name='mainadmin_course_requests'),
    path('mainadmin/course-requests/<int:enrollment_id>/<str:action>/', views.admin_course_request_action_view, name='mainadmin_course_request_action'),
    path('mainadmin/demo-interviews/', views.admin_demo_interviews_view, name='mainadmin_demo_interviews'),
    path('mainadmin/demo-interviews/<int:pk>/edit/', views.admin_demo_interview_edit_view, name='mainadmin_demo_interview_edit'),
    path('mainadmin/demo-interviews/<int:pk>/delete/', views.admin_demo_interview_delete_view, name='mainadmin_demo_interview_delete'),
    path('mainadmin/quizzes/', views.admin_quizzes_view, name='mainadmin_quizzes'),
    path('mainadmin/ads/', views.admin_ads_view, name='mainadmin_ads'),
    path('mainadmin/ads/create/', views.admin_ad_create_view, name='mainadmin_ad_create'),
    path('mainadmin/ads/<int:pk>/edit/', views.admin_ad_edit_view, name='mainadmin_ad_edit'),
    path('mainadmin/ads/<int:pk>/delete/', views.admin_ad_delete_view, name='mainadmin_ad_delete'),
    path('mainadmin/ads/<int:pk>/toggle/', views.admin_ad_toggle_view, name='mainadmin_ad_toggle'),
    path('mainadmin/ads/<int:pk>/broadcast/', views.admin_ad_broadcast_view, name='mainadmin_ad_broadcast'),
    path('mainadmin/settings/', views.admin_settings_view, name='mainadmin_settings'),
    path('mainadmin/audit-logs/', views.admin_audit_logs_view, name='mainadmin_audit_logs'),
]
