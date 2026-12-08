import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse, FileResponse, Http404
from django.views.decorators.http import require_POST
from django.db.models import Q, Count
from django.contrib import messages
from django.contrib.auth import get_user_model

from .models import TrainerProfile, TrainerDemoVideo, TrainerMaterial, TrainerInquiry

User = get_user_model()


def trainer_directory_view(request):
    """
    Public Marketplace / Directory of Industry Trainers and Mentors.
    Filterable by expertise (Python, React, System Design, DSA, etc.),
    search keywords, and verification status.
    """
    search_q = request.GET.get('q', '').strip()
    expertise_filter = request.GET.get('skill', '').strip()

    trainers = TrainerProfile.objects.filter(is_verified=True).prefetch_related('demo_videos', 'materials')

    if search_q:
        trainers = trainers.filter(
            Q(full_name__icontains=search_q) |
            Q(headline__icontains=search_q) |
            Q(current_company__icontains=search_q) |
            Q(bio__icontains=search_q)
        )

    if expertise_filter:
        trainers = trainers.filter(
            Q(headline__icontains=expertise_filter) |
            Q(bio__icontains=expertise_filter) |
            Q(expertise_areas__icontains=expertise_filter)
        )

    # Distinct technical skills for filter chips
    popular_skills = [
        'Python', 'System Design', 'React', 'Data Structures', 'Machine Learning', 'DevOps', 'SQL', 'HR & Behavioral'
    ]

    total_videos = TrainerDemoVideo.objects.count()
    total_materials = TrainerMaterial.objects.count()

    context = {
        'trainers': trainers,
        'search_query': search_q,
        'selected_skill': expertise_filter,
        'popular_skills': popular_skills,
        'total_trainers': trainers.count(),
        'total_videos': total_videos,
        'total_materials': total_materials,
    }
    return render(request, 'trainers/trainer_directory.html', context)


def trainer_detail_view(request, slug=None, pk=None):
    """
    Complete Public Showcase for an Individual Trainer:
    - Profile credentials & stats
    - Embedded YouTube Demo Videos
    - Free Downloadable Study Materials (Cheat Sheets, Notes)
    - 1-on-1 Mock Interview Inquiry Modal
    """
    if pk:
        trainer = get_object_or_404(TrainerProfile, pk=pk)
    else:
        trainer = get_object_or_404(TrainerProfile, slug=slug)

    demo_videos = trainer.demo_videos.all().order_by('-created_at')
    materials = trainer.materials.all().order_by('-created_at')

    # Handle Candidate Inquiry Submission (Mock session booking)
    if request.method == 'POST' and 'inquiry_submit' in request.POST:
        c_name = request.POST.get('candidate_name', '').strip()
        c_email = request.POST.get('candidate_email', '').strip()
        c_phone = request.POST.get('candidate_phone', '').strip()
        c_role = request.POST.get('target_role', '').strip()
        c_msg = request.POST.get('message', '').strip()
        c_date = request.POST.get('preferred_date', '').strip()

        if c_name and c_email and c_msg:
            TrainerInquiry.objects.create(
                trainer=trainer,
                candidate_name=c_name,
                candidate_email=c_email,
                candidate_phone=c_phone,
                target_role=c_role or "Software Engineering",
                message=c_msg,
                preferred_date=c_date
            )
            messages.success(request, f"Your mock interview request has been sent to {trainer.full_name}! They will contact you via email shortly.")
            return redirect('trainer_detail', slug=trainer.slug)
        else:
            messages.error(request, "Please fill in all required fields (Name, Email, Message).")

    context = {
        'trainer': trainer,
        'demo_videos': demo_videos,
        'materials': materials,
        'total_videos': demo_videos.count(),
        'total_materials': materials.count(),
    }
    return render(request, 'trainers/trainer_detail.html', context)


def trainer_register_view(request):
    """
    Onboarding Form for new Trainers, Mentors, and Subject Matter Experts.
    Allows trainers to register their profile, list their expertise, and join the platform.
    """
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        headline = request.POST.get('headline', '').strip()
        company = request.POST.get('current_company', '').strip()
        current_role = request.POST.get('current_role', 'Senior Technical Mentor').strip()
        years_exp = int(request.POST.get('years_of_experience', 5) or 5)
        bio = request.POST.get('bio', '').strip()
        skills_raw = request.POST.get('expertise_areas', '')
        skills_list = [s.strip() for s in skills_raw.split(',') if s.strip()]
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        linkedin = request.POST.get('linkedin_url', '').strip()
        github = request.POST.get('github_url', '').strip()
        youtube = request.POST.get('youtube_channel', '').strip()
        avatar_file = request.FILES.get('avatar')
        if avatar_file:
            import os
            ext = os.path.splitext(avatar_file.name)[1].lower()
            if ext not in {'.jpg', '.jpeg', '.png', '.webp'}:
                messages.error(request, "Invalid profile image format. Allowed formats: JPG, JPEG, PNG, WEBP.")
                return redirect('trainer_register')
            if avatar_file.size > 3 * 1024 * 1024:
                messages.error(request, "Profile image must be 3 MB or smaller.")
                return redirect('trainer_register')

        from urllib.parse import urlparse
        for label, link_val in [('LinkedIn', linkedin), ('GitHub', github), ('YouTube', youtube)]:
            if link_val and urlparse(link_val).scheme not in ('http', 'https'):
                messages.error(request, f"Invalid {label} URL. Please use a valid http:// or https:// link.")
                return redirect('trainer_register')

        if full_name and headline and bio:
            trainer = TrainerProfile.objects.create(
                user=request.user if request.user.is_authenticated else None,
                full_name=full_name,
                headline=headline,
                current_company=company or "Independent Tech Mentor",
                current_role=current_role,
                years_of_experience=years_exp,
                bio=bio,
                expertise_areas=skills_list,
                email=email or (request.user.email if request.user.is_authenticated else ""),
                phone=phone,
                linkedin_url=linkedin,
                github_url=github,
                youtube_channel=youtube,
                avatar=avatar_file,
                is_verified=True,  # Instant activation
            )
            messages.success(request, f"Welcome to DeviX Faculty, {full_name}! Your trainer profile is now live. You can now upload your demo lectures and free study materials.")
            return redirect('trainer_dashboard')
        else:
            messages.error(request, "Please provide your Full Name, Headline, and Bio.")

    # Pre-fill if logged in
    user_info = {}
    if request.user.is_authenticated:
        user_info['full_name'] = request.user.full_name
        user_info['email'] = request.user.email

    context = {
        'user_info': user_info
    }
    return render(request, 'trainers/trainer_register.html', context)


@login_required
def trainer_dashboard_view(request):
    """
    Trainer Portal:
    - View stats (videos, materials, downloads, candidate inquiries)
    - Upload YouTube Demo Videos
    - Upload Free PDF Teaching Materials / Cheat Sheets
    - Review incoming mock session inquiries
    """
    trainer = TrainerProfile.objects.filter(user=request.user).first()
    if not trainer:
        # Check if trainer with matching email exists
        trainer = TrainerProfile.objects.filter(email=request.user.email).first()
        if trainer and not trainer.user:
            trainer.user = request.user
            trainer.save()

    if not trainer:
        # Prompt user to create trainer profile first
        messages.info(request, "Please set up your Trainer profile first to access your instructor console.")
        return redirect('trainer_register')

    # Handle Upload New Demo Video
    if request.method == 'POST' and 'upload_video' in request.POST:
        v_title = request.POST.get('video_title', '').strip()
        v_url = request.POST.get('youtube_url', '').strip()
        v_topic = request.POST.get('topic', 'Software Engineering').strip()
        v_duration = int(request.POST.get('duration_minutes', 25) or 25)
        v_diff = request.POST.get('difficulty', 'Intermediate')
        v_desc = request.POST.get('video_description', '').strip()

        if v_title and v_url:
            from urllib.parse import urlparse
            parsed_v = urlparse(v_url)
            if parsed_v.scheme not in ('http', 'https') or not any(
                host in parsed_v.netloc.lower() for host in ('youtube.com', 'youtu.be')
            ):
                messages.error(request, "Please provide a valid YouTube video URL (youtube.com or youtu.be).")
                return redirect('trainer_dashboard')
            TrainerDemoVideo.objects.create(
                trainer=trainer,
                title=v_title,
                youtube_url=v_url,
                topic=v_topic,
                duration_minutes=v_duration,
                difficulty=v_diff,
                description=v_desc
            )
            messages.success(request, f"Demo lecture '{v_title}' successfully published to your profile!")
            return redirect('trainer_dashboard')
        else:
            messages.error(request, "Please provide both Video Title and YouTube Link.")

    # Handle Upload Free Teaching Material
    if request.method == 'POST' and 'upload_material' in request.POST:
        m_title = request.POST.get('material_title', '').strip()
        m_cat = request.POST.get('category', 'Cheat Sheet')
        m_desc = request.POST.get('material_description', '').strip()
        m_file = request.FILES.get('material_file')
        m_ext_link = request.POST.get('external_link', '').strip()
        m_type = request.POST.get('file_type', 'PDF').upper()

        if m_title and (m_file or m_ext_link):
            if m_file:
                import os
                ext = os.path.splitext(m_file.name)[1].lower()
                if ext not in {'.pdf', '.doc', '.docx', '.ppt', '.pptx', '.txt', '.md', '.zip'}:
                    messages.error(request, "Unsupported material file type. Allowed: PDF, DOC, DOCX, PPT, PPTX, TXT, MD, ZIP.")
                    return redirect('trainer_dashboard')
                if m_file.size > 10 * 1024 * 1024:
                    messages.error(request, "Study material file exceeds the 10 MB upload limit.")
                    return redirect('trainer_dashboard')
            if m_ext_link:
                from urllib.parse import urlparse
                if urlparse(m_ext_link).scheme not in ('http', 'https'):
                    messages.error(request, "External download link must start with http:// or https://.")
                    return redirect('trainer_dashboard')
            file_mb = round(m_file.size / (1024 * 1024), 2) if m_file else 1.0
            TrainerMaterial.objects.create(
                trainer=trainer,
                title=m_title,
                category=m_cat,
                description=m_desc or "Comprehensive interview preparation study resource.",
                file=m_file,
                external_link=m_ext_link,
                file_type=m_type,
                file_size_mb=file_mb
            )
            messages.success(request, f"Free teaching material '{m_title}' uploaded and available to candidates!")
            return redirect('trainer_dashboard')
        else:
            messages.error(request, "Please provide a Material Title and upload a file or external download link.")

    videos = trainer.demo_videos.all().order_by('-created_at')
    materials = trainer.materials.all().order_by('-created_at')
    inquiries = trainer.inquiries.all().order_by('-created_at')

    total_downloads = sum(m.downloads_count for m in materials)

    context = {
        'trainer': trainer,
        'videos': videos,
        'materials': materials,
        'inquiries': inquiries,
        'total_downloads': total_downloads,
    }
    return render(request, 'trainers/trainer_dashboard.html', context)


def trainer_material_download_view(request, pk):
    """
    Downloads or redirects to free teaching material and increments download counter.
    """
    material = get_object_or_404(TrainerMaterial, pk=pk)
    material.downloads_count += 1
    material.save(update_fields=['downloads_count'])

    if material.file:
        try:
            return FileResponse(material.file.open(), as_attachment=True, filename=material.file.name.split('/')[-1])
        except Exception:
            pass

    if material.external_link:
        return redirect(material.external_link)

    # Fallback to trainer detail
    messages.info(request, f"Downloaded '{material.title}'.")
    return redirect('trainer_detail', slug=material.trainer.slug)
