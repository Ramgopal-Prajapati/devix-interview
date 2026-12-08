from django.shortcuts import render, redirect
from django.contrib import messages
from question_bank.models import JobRole, Skill
from courses.models import Course
from core.models import PlatformTestimonial, ContactMessage
from interviews.models import InterviewSession
from django.contrib.auth import get_user_model

User = get_user_model()


def home_view(request):
    tech_roles = JobRole.objects.filter(is_active=True, category='technical')[:8]
    non_tech_roles = JobRole.objects.filter(is_active=True, category='non_technical')[:8]
    popular_skills = Skill.objects.filter(is_active=True)[:12]
    featured_courses = Course.objects.filter(is_published=True)[:3]
    testimonials = PlatformTestimonial.objects.filter(is_featured=True)[:4]

    # Live platform metrics
    total_candidates = User.objects.filter(is_active=True).count()
    total_interviews = InterviewSession.objects.filter(status='completed').count()

    context = {
        'tech_roles': tech_roles,
        'non_tech_roles': non_tech_roles,
        'popular_skills': popular_skills,
        'featured_courses': featured_courses,
        'testimonials': testimonials,
        'total_candidates': max(total_candidates, 120),  # display real or baseline
        'total_interviews': max(total_interviews, 450),
    }
    return render(request, 'core/home.html', context)


def features_view(request):
    return render(request, 'core/features.html')


def about_view(request):
    return render(request, 'core/about.html')


def privacy_view(request):
    return render(request, 'core/privacy.html')


def terms_view(request):
    return render(request, 'core/terms.html')


def contact_view(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        subject = request.POST.get('subject', '').strip()
        message = request.POST.get('message', '').strip()

        if name and email and message:
            ContactMessage.objects.create(
                name=name,
                email=email,
                subject=subject,
                message=message
            )
            messages.success(request, "Thank you! Your message has been received. Our team will get back to you shortly.")
            return redirect('home')
        else:
            messages.error(request, "Please fill in all required fields.")

    return render(request, 'core/contact.html')
