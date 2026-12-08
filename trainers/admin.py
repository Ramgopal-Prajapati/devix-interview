from django.contrib import admin
from .models import TrainerProfile, TrainerDemoVideo, TrainerMaterial, TrainerInquiry


@admin.register(TrainerProfile)
class TrainerProfileAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'current_company', 'current_role', 'years_of_experience', 'rating', 'is_verified', 'is_featured', 'order')
    list_filter = ('is_verified', 'is_featured', 'current_company')
    search_fields = ('full_name', 'headline', 'current_company', 'bio')
    prepopulated_fields = {'slug': ('full_name',)}


@admin.register(TrainerDemoVideo)
class TrainerDemoVideoAdmin(admin.ModelAdmin):
    list_display = ('title', 'trainer', 'topic', 'difficulty', 'duration_minutes', 'views_count', 'created_at')
    list_filter = ('topic', 'difficulty', 'trainer')
    search_fields = ('title', 'description', 'youtube_url')


@admin.register(TrainerMaterial)
class TrainerMaterialAdmin(admin.ModelAdmin):
    list_display = ('title', 'trainer', 'category', 'file_type', 'downloads_count', 'created_at')
    list_filter = ('category', 'file_type', 'trainer')
    search_fields = ('title', 'description')


@admin.register(TrainerInquiry)
class TrainerInquiryAdmin(admin.ModelAdmin):
    list_display = ('candidate_name', 'candidate_email', 'trainer', 'target_role', 'status', 'created_at')
    list_filter = ('status', 'trainer')
    search_fields = ('candidate_name', 'candidate_email', 'message')
