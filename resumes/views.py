import json
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST, require_GET
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from .models import Resume
from .ai_enhancer import (
    calculate_ats_score,
    enhance_professional_summary,
    enhance_bullet_point,
    suggest_ats_skills_for_role,
    generate_full_ats_resume
)


def resume_builder_view(request, resume_id=None):
    """
    Main interactive AI Resume Builder studio:
    - Left accordion form editor with AI enhancers
    - Right real-time live preview of 4 ATS-friendly templates
    - ATS score calculation & export controls
    """
    resume = None
    if resume_id:
        if request.user.is_authenticated:
            resume = get_object_or_404(Resume, id=resume_id, user=request.user)
        else:
            anon_ids = request.session.get('anon_resume_ids', [])
            resume = get_object_or_404(Resume.objects.filter(id__in=anon_ids), id=resume_id, user__isnull=True)

    # Initial data defaults if creating new resume
    initial_data = {
        'title': 'Full Stack Software Engineer Resume',
        'target_role': 'Full Stack Software Engineer',
        'template_choice': 'modern',
        'color_theme': 'cyan',
        'full_name': (request.user.full_name or request.user.email) if request.user.is_authenticated else '',
        'job_title': 'Full Stack Software Engineer',
        'email': request.user.email if request.user.is_authenticated else '',
        'phone': getattr(getattr(request.user, 'profile', None), 'phone_number', '') if request.user.is_authenticated else '',
        'location': 'New Delhi, India / Remote',
        'linkedin_url': 'https://linkedin.com/in/candidate',
        'github_url': 'https://github.com/candidate',
        'portfolio_url': '',
        'summary': 'Results-driven Full Stack Engineer with expertise in building scalable web architectures, microservices, and high-performance databases. Adept in clean code principles, automated test pipelines, and agile delivery.',
        'experiences': [
            {
                'company': 'Tech Innovations Corp',
                'position': 'Software Engineer',
                'location': 'Bangalore, India',
                'start_date': 'Jan 2024',
                'end_date': 'Present',
                'is_current': True,
                'bullet_points': [
                    'Architected and deployed 12+ RESTful microservices in Python and Django, reducing API response times by 35%.',
                    'Spearheaded database query optimization for PostgreSQL, cutting slow queries by 42% across high-traffic endpoints.',
                    'Engineered automated CI/CD deployment pipelines using Docker and GitHub Actions, accelerating sprint releases.'
                ]
            },
            {
                'company': 'Nexus Software Solutions',
                'position': 'Junior Backend Developer',
                'location': 'Hyderabad, India',
                'start_date': 'Jun 2022',
                'end_date': 'Dec 2023',
                'is_current': False,
                'bullet_points': [
                    'Developed asynchronous worker tasks using Celery and Redis, improving background job processing speed by 28%.',
                    'Wrote comprehensive unit and integration tests using PyTest, achieving 88% overall code coverage.',
                    'Collaborated with frontend React engineers to deliver responsive customer-facing dashboard features.'
                ]
            }
        ],
        'educations': [
            {
                'institution': 'Indian Institute of Technology / Leading University',
                'degree': 'Bachelor of Technology in Computer Science & Engineering',
                'start_date': '2018',
                'end_date': '2022',
                'gpa': '8.6 / 10.0',
                'highlights': 'Specialized in Distributed Systems, Algorithms, and Database Management.'
            }
        ],
        'skills': {
            'technical_skills': ['Python 3.12', 'Django', 'FastAPI', 'JavaScript (ES6+)', 'SQL', 'HTML5/CSS3'],
            'frameworks': ['Django REST Framework', 'React.js', 'Celery', 'PyTest', 'Tailwind CSS'],
            'tools_databases': ['PostgreSQL', 'Redis', 'Docker', 'Git/GitHub', 'Linux', 'AWS (EC2/S3)'],
            'soft_skills': ['System Architecture', 'Root-Cause Analysis', 'Cross-Functional Collaboration', 'Agile/Scrum']
        },
        'projects': [
            {
                'name': 'DeviX AI Interview Simulator',
                'tech_stack': 'Python, Django, WebRTC, Edge-TTS, PostgreSQL',
                'description': 'Real-time conversational AI interview assessment platform with adaptive question scheduling, neural Indian voice synthesis, and automated rubric scoring.',
                'live_url': 'https://devix.ai',
                'repo_url': 'https://github.com/candidate/devix-platform'
            },
            {
                'name': 'High-Throughput E-Commerce API Engine',
                'tech_stack': 'Django REST Framework, Redis Caching, Celery, Stripe',
                'description': 'Engineered modular payments and order processing backend supporting 5,000+ simultaneous checkout requests with zero race conditions.',
                'live_url': '',
                'repo_url': 'https://github.com/candidate/ecommerce-backend'
            }
        ],
        'certifications': [
            {
                'name': 'AWS Certified Solutions Architect - Associate',
                'issuer': 'Amazon Web Services',
                'issue_date': '2023',
                'credential_url': ''
            },
            {
                'name': 'Professional Python Developer Certification',
                'issuer': 'Python Institute',
                'issue_date': '2022',
                'credential_url': ''
            }
        ]
    }

    if resume:
        initial_data = {
            'id': resume.id,
            'title': resume.title,
            'target_role': resume.target_role,
            'template_choice': resume.template_choice,
            'color_theme': resume.color_theme,
            'full_name': resume.full_name,
            'job_title': resume.job_title,
            'email': resume.email,
            'phone': resume.phone,
            'location': resume.location,
            'linkedin_url': resume.linkedin_url,
            'github_url': resume.github_url,
            'portfolio_url': resume.portfolio_url,
            'summary': resume.summary,
            'experiences': resume.experiences,
            'educations': resume.educations,
            'skills': resume.skills,
            'projects': resume.projects,
            'certifications': resume.certifications,
            'ats_score': resume.ats_score,
            'ats_feedback': resume.ats_feedback,
        }

    ats_eval = calculate_ats_score(initial_data)

    context = {
        'resume': resume,
        'resume_id': resume.id if resume else None,
        'initial_data_json': json.dumps(initial_data),
        'ats_eval': ats_eval,
    }
    return render(request, 'resumes/resume_builder.html', context)


@login_required
def resume_list_view(request):
    """
    Candidate's saved resumes list dashboard.
    """
    resumes = Resume.objects.filter(user=request.user)
    return render(request, 'resumes/resume_list.html', {'resumes': resumes})


@require_POST
def api_ai_enhance_summary_view(request):
    """
    AJAX endpoint: Generates/enhances candidate's professional summary with ATS keywords.
    """
    try:
        data = json.loads(request.body)
        role = data.get('target_role', '')
        summary = data.get('summary', '')
        skills = data.get('skills', [])
        if isinstance(skills, str):
            skills = [s.strip() for s in skills.split(',') if s.strip()]
        elif isinstance(skills, dict):
            flattened = []
            for v in skills.values():
                if isinstance(v, list):
                    flattened.extend(v)
                elif isinstance(v, str):
                    flattened.extend([s.strip() for s in v.split(',') if s.strip()])
            skills = flattened

        enhanced = enhance_professional_summary(role, summary, skills, user=request.user)
        return JsonResponse({'success': True, 'enhanced_summary': enhanced})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@require_POST
def api_ai_enhance_bullet_view(request):
    """
    AJAX endpoint: Converts raw duty description into high-impact action-verb ATS metric bullet.
    """
    try:
        data = json.loads(request.body)
        job_title = data.get('job_title', '')
        raw_bullet = data.get('raw_bullet', '')
        enhanced = enhance_bullet_point(job_title, raw_bullet, user=request.user)
        return JsonResponse({'success': True, 'enhanced_bullet': enhanced})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@require_POST
def api_ai_suggest_skills_view(request):
    """
    AJAX endpoint: Returns top ATS keywords and categorization for target role.
    """
    try:
        data = json.loads(request.body)
        role = data.get('target_role', '')
        suggestions = suggest_ats_skills_for_role(role)
        return JsonResponse({'success': True, 'suggestions': suggestions})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@require_POST
def api_ai_generate_full_resume_view(request):
    """
    AJAX endpoint: Generates a complete, ATS-friendly resume from candidate's basic details:
    Target Role, Experience, Key Skills, Target Company, and Preferred Template.
    """
    try:
        data = json.loads(request.body)
        if request.user.is_authenticated:
            if not data.get('full_name'):
                data['full_name'] = request.user.full_name or request.user.email
            if not data.get('email'):
                data['email'] = request.user.email
            if not data.get('phone') and hasattr(request.user, 'profile'):
                data['phone'] = getattr(request.user.profile, 'phone_number', '')

        generated_resume = generate_full_ats_resume(data, user=request.user)
        ats_eval = calculate_ats_score(generated_resume)
        generated_resume['ats_score'] = ats_eval.get('score', 94)

        return JsonResponse({
            'success': True,
            'resume': generated_resume,
            'ats_eval': ats_eval
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@require_POST
def api_calculate_ats_view(request):
    """
    AJAX endpoint: Calculates live ATS compatibility score & recommendations.
    """
    try:
        data = json.loads(request.body)
        eval_result = calculate_ats_score(data)
        return JsonResponse({'success': True, 'eval': eval_result})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@require_POST
def api_save_resume_view(request):
    """
    AJAX endpoint: Saves or updates candidate's resume in database.
    """
    try:
        data = json.loads(request.body)
        resume_id = data.get('id')

        # Calculate ATS score before saving
        ats_eval = calculate_ats_score(data)

        defaults = {
            'title': data.get('title') or 'My Technical Resume',
            'target_role': data.get('target_role') or 'Software Engineer',
            'template_choice': data.get('template_choice') or 'modern',
            'color_theme': data.get('color_theme') or 'cyan',
            'full_name': data.get('full_name') or '',
            'job_title': data.get('job_title') or '',
            'email': data.get('email') or '',
            'phone': data.get('phone') or '',
            'location': data.get('location') or '',
            'linkedin_url': data.get('linkedin_url') or '',
            'github_url': data.get('github_url') or '',
            'portfolio_url': data.get('portfolio_url') or '',
            'summary': data.get('summary') or '',
            'experiences': data.get('experiences') or [],
            'educations': data.get('educations') or [],
            'skills': data.get('skills') or {},
            'projects': data.get('projects') or [],
            'certifications': data.get('certifications') or [],
            'ats_score': ats_eval.get('score', 75),
            'ats_feedback': ats_eval.get('feedback', []),
        }

        user = request.user if request.user.is_authenticated else None

        if resume_id:
            if user:
                resume = get_object_or_404(Resume, id=resume_id, user=user)
            else:
                anon_ids = request.session.get('anon_resume_ids', [])
                resume = get_object_or_404(Resume.objects.filter(id__in=anon_ids), id=resume_id, user__isnull=True)
            for k, v in defaults.items():
                setattr(resume, k, v)
            resume.save()
        else:
            resume = Resume.objects.create(user=user, **defaults)
            if not user:
                anon_ids = request.session.get('anon_resume_ids', [])
                if resume.id not in anon_ids:
                    anon_ids.append(resume.id)
                    request.session['anon_resume_ids'] = anon_ids

        return JsonResponse({
            'success': True,
            'resume_id': resume.id,
            'message': 'Resume saved successfully!',
            'ats_score': resume.ats_score,
            'preview_url': f'/resume-builder/{resume.id}/preview/'
        })
    except Exception as e:
        from django.http import Http404
        if isinstance(e, Http404):
            return JsonResponse({'success': False, 'error': 'Resume not found.'}, status=404)
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


def resume_preview_view(request, resume_id):
    """
    Standalone clean print & export view for the generated resume.
    Optimized for zero-clutter printing and A4/Letter PDF generation.
    """
    anon_ids = request.session.get('anon_resume_ids', [])
    if request.user.is_authenticated:
        from django.db.models import Q
        resume = get_object_or_404(
            Resume.objects.filter(Q(user=request.user) | Q(user__isnull=True, id__in=anon_ids)),
            id=resume_id,
        )
    else:
        resume = get_object_or_404(
            Resume.objects.filter(id__in=anon_ids),
            id=resume_id,
            user__isnull=True,
        )
    return render(request, 'resumes/resume_preview.html', {'resume': resume})


@login_required
def resume_delete_view(request, resume_id):
    """
    Delete candidate's saved resume.
    """
    resume = get_object_or_404(Resume, id=resume_id, user=request.user)
    if request.method == 'POST':
        resume.delete()
        messages.success(request, "Resume deleted successfully.")
        return redirect('resume_list')
    return redirect('resume_list')
