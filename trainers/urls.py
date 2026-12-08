from django.urls import path
from . import views

urlpatterns = [
    path('trainers/', views.trainer_directory_view, name='trainer_directory'),
    path('trainers/register/', views.trainer_register_view, name='trainer_register_alias'),
    path('trainers/become-a-trainer/', views.trainer_register_view, name='trainer_register'),
    path('trainers/dashboard/', views.trainer_dashboard_view, name='trainer_dashboard'),
    path('trainers/materials/<int:pk>/download/', views.trainer_material_download_view, name='trainer_material_download'),
    path('trainers/<slug:slug>/', views.trainer_detail_view, name='trainer_detail'),
    path('trainers/id/<int:pk>/', views.trainer_detail_view, name='trainer_detail_pk'),
]
