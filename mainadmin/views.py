from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import user_passes_test
from django.contrib import messages
from django.db.models import Avg, Count
from django.core.paginator import Paginator
from django.contrib.auth import get_user_model
from django.utils.text import slugify

from django.utils import timezone
from accounts.models import UserProfile
from interviews.models import InterviewSession, InterviewQuestion, AnswerEvaluation, DemoInterview
from question_bank.models import JobRole, Skill, Question, QuestionSkill
from courses.models import Course, CourseEnrollment, LessonProgress
from ai_engine.models import PlatformSetting, AIUsageLog
from ai_engine.gemini_client import test_gemini_connection, normalize_gemini_model, DEFAULT_GEMINI_MODEL
from notifications.models import Notification
from quizzes.models import QuizCategory, Quiz, QuizQuestion, QuizChoice, QuizAttempt
from ads.models import Advertisement
from .models import AuditLog

User = get_user_model()


def is_staff_check(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


def admin_login_view(request):
    """
    Dedicated Secure Admin Login Portal.
    """
    if request.user.is_authenticated and (request.user.is_staff or request.user.is_superuser):
        return redirect('mainadmin_dashboard')

    if request.method == 'POST':
        from django.core.cache import cache

        email = request.POST.get('email', '').strip()
        password = request.POST.get('password')
        raw_ip = (request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')[0].strip() or request.META.get('REMOTE_ADDR', '')).strip()
        client_ip = raw_ip or 'unknown'
        ip_key = f"admin_login_fail_ip:{client_ip}"
        email_key = f"admin_login_fail_id:{email.lower()}" if email else ""
        ip_fails = cache.get(ip_key, 0)
        email_fails = cache.get(email_key, 0) if email_key else 0

        if ip_fails >= 5 or email_fails >= 5:
            AuditLog.log_action(
                action='ADMIN_LOGIN_RATE_LIMITED',
                user=None,
                target_model='AdminAuth',
                target_id=email[:80],
                details={'reason': f'Rate-limited admin login attempt from IP {client_ip}'},
                ip_address=raw_ip or None,
            )
            messages.error(request, "Too many failed administrator login attempts. Please wait 15 minutes and try again.")
            return render(request, 'mainadmin/admin_login.html', status=429)

        user = authenticate(request, email=email, password=password)
        if not user:
            user = authenticate(request, username=email, password=password)

        if not (user and (user.is_staff or user.is_superuser)):
            cache.set(ip_key, ip_fails + 1, 900)
            if email_key:
                cache.set(email_key, email_fails + 1, 900)
        else:
            cache.delete(ip_key)
            if email_key:
                cache.delete(email_key)

        if user:
            if user.is_staff or user.is_superuser:
                login(request, user)
                AuditLog.log_action(
                    action="ADMIN_LOGIN",
                    user=user,
                    details={"email": email},
                    ip_address=request.META.get('REMOTE_ADDR')
                )
                messages.success(request, f"Welcome to DeviX Admin Portal, {user.full_name}!")
                return redirect('mainadmin_dashboard')
            else:
                messages.error(
                    request,
                    f"Account '{user.email}' is currently a student account and lacks administrator/staff permissions. Please log in with an administrator account."
                )
        else:
            messages.error(request, "Invalid administrator email or password. Please verify your credentials.")

    return render(request, 'mainadmin/admin_login.html')


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_logout_view(request):
    AuditLog.log_action(
        action="ADMIN_LOGOUT",
        user=request.user,
        ip_address=request.META.get('REMOTE_ADDR')
    )
    logout(request)
    messages.info(request, "Administrator session ended.")
    return redirect('mainadmin_login')


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def mainadmin_dashboard(request):
    """
    Admin Overview: system metrics, platform score, enrollments, AI health, recent activity.
    """
    total_users = User.objects.count()
    active_users = User.objects.filter(is_active=True).count()
    total_interviews = InterviewSession.objects.count()
    completed_interviews = InterviewSession.objects.filter(status='completed')
    completed_count = completed_interviews.count()

    avg_score = round(completed_interviews.aggregate(Avg('total_score'))['total_score__avg'] or 0.0, 1)
    total_enrollments = CourseEnrollment.objects.count()

    recent_sessions = InterviewSession.objects.order_by('-created_at')[:5]
    recent_audit = AuditLog.objects.order_by('-created_at')[:6]
    recent_ai_logs = AIUsageLog.objects.order_by('-created_at')[:5]

    active_provider = PlatformSetting.get_setting("ACTIVE_AI_PROVIDER", "GEMINI")

    pending_course_requests_count = CourseEnrollment.objects.filter(status='pending').count()

    context = {
        'total_users': total_users,
        'active_users': active_users,
        'total_interviews': total_interviews,
        'completed_interviews': completed_count,
        'avg_platform_score': avg_score,
        'total_enrollments': total_enrollments,
        'pending_course_requests_count': pending_course_requests_count,
        'recent_sessions': recent_sessions,
        'recent_audit': recent_audit,
        'recent_ai_logs': recent_ai_logs,
        'active_provider': active_provider,
    }
    return render(request, 'mainadmin/dashboard.html', context)


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_users_view(request):
    users_list = User.objects.all().order_by('-date_joined')
    q = request.GET.get('q', '').strip()
    if q:
        users_list = users_list.filter(email__icontains=q) | users_list.filter(full_name__icontains=q)

    # Status toggle
    if request.method == 'POST' and 'toggle_user_id' in request.POST:
        uid = request.POST.get('toggle_user_id')
        target_user = get_object_or_404(User, id=uid)
        if not target_user.is_superuser:
            target_user.is_active = not target_user.is_active
            target_user.save()
            AuditLog.log_action(
                action="USER_STATUS_CHANGE",
                user=request.user,
                target_model="User",
                target_id=str(target_user.id),
                details={"target_email": target_user.email, "new_active": target_user.is_active}
            )
            messages.success(request, f"User {target_user.email} status toggled.")
            return redirect('mainadmin_users')

    paginator = Paginator(users_list, 15)
    page = request.GET.get('page')
    users = paginator.get_page(page)

    return render(request, 'mainadmin/users.html', {'users': users, 'search_query': q})


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_interviews_view(request):
    interviews_list = InterviewSession.objects.all().select_related(
        'user', 'configuration__job_role'
    ).order_by('-created_at')

    status_filter = request.GET.get('status')
    if status_filter:
        interviews_list = interviews_list.filter(status=status_filter)

    paginator = Paginator(interviews_list, 15)
    page = request.GET.get('page')
    sessions = paginator.get_page(page)

    return render(request, 'mainadmin/interviews.html', {'sessions': sessions, 'status_filter': status_filter})


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_questions_view(request):
    questions_list = Question.objects.all().select_related('job_role').order_by('-id')

    sec_filter = request.GET.get('section')
    if sec_filter:
        questions_list = questions_list.filter(section_type=sec_filter)

    paginator = Paginator(questions_list, 15)
    page = request.GET.get('page')
    questions = paginator.get_page(page)

    return render(request, 'mainadmin/questions.html', {'questions': questions, 'sec_filter': sec_filter})


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_question_create_view(request):
    roles = JobRole.objects.filter(is_active=True)
    skills = Skill.objects.filter(is_active=True)

    if request.method == 'POST':
        section_type = request.POST.get('section_type')
        role_id = request.POST.get('job_role')
        skill_ids = request.POST.getlist('skills')
        difficulty = request.POST.get('difficulty')
        question_type = request.POST.get('question_type')
        question_text = request.POST.get('question_text', '').strip()
        starter_code = request.POST.get('starter_code', '').strip()
        expected_answer = request.POST.get('expected_answer', '').strip()

        job_role = JobRole.objects.filter(id=role_id).first() if role_id else None

        q = Question.objects.create(
            section_type=section_type,
            job_role=job_role,
            difficulty=difficulty,
            question_type=question_type,
            question_text=question_text,
            starter_code=starter_code,
            expected_answer=expected_answer,
            is_active=True
        )

        for sk_id in skill_ids:
            sk = Skill.objects.filter(id=sk_id).first()
            if sk:
                QuestionSkill.objects.create(question=q, skill=sk, is_primary=True)

        AuditLog.log_action(
            action="QUESTION_CREATED",
            user=request.user,
            target_model="Question",
            target_id=str(q.id),
            details={"text": question_text[:40]}
        )
        messages.success(request, "New question successfully created in question bank.")
        return redirect('mainadmin_questions')

    return render(request, 'mainadmin/question_create.html', {'roles': roles, 'skills': skills})


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_roles_view(request):
    roles = JobRole.objects.all().order_by('name')

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        category = request.POST.get('category', 'technical')
        desc = request.POST.get('description', '').strip()
        icon = request.POST.get('icon_class', 'fa-solid fa-briefcase').strip()

        if name:
            JobRole.objects.create(
                name=name,
                slug=slugify(name),
                category=category,
                description=desc,
                icon_class=icon
            )
            AuditLog.log_action(
                action="ROLE_CREATED",
                user=request.user,
                target_model="JobRole",
                details={"name": name, "category": category}
            )
            messages.success(request, f"Job Role '{name}' created successfully.")
            return redirect('mainadmin_roles')

    return render(request, 'mainadmin/roles.html', {'roles': roles})


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_skills_view(request):
    skills = Skill.objects.all().order_by('name')

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        category = request.POST.get('category', 'technical')
        desc = request.POST.get('description', '').strip()

        if name:
            Skill.objects.create(
                name=name,
                slug=slugify(name),
                category=category,
                description=desc
            )
            AuditLog.log_action(
                action="SKILL_CREATED",
                user=request.user,
                target_model="Skill",
                details={"name": name, "category": category}
            )
            messages.success(request, f"Skill '{name}' created successfully.")
            return redirect('mainadmin_skills')

    return render(request, 'mainadmin/skills.html', {'skills': skills})


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_courses_view(request):
    courses = Course.objects.all().order_by('-created_at')

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        category = request.POST.get('category', 'technical')
        difficulty = request.POST.get('difficulty', 'Beginner')
        price = float(request.POST.get('price', 0.0) or 0.0)
        is_free = price == 0.0
        desc = request.POST.get('description', '').strip()
        instructor = request.POST.get('instructor', 'DeviX Faculty').strip()

        if title:
            Course.objects.create(
                title=title,
                slug=slugify(title),
                category=category,
                difficulty=difficulty,
                price=price,
                is_free=is_free,
                description=desc,
                instructor=instructor
            )
            AuditLog.log_action(
                action="COURSE_CREATED",
                user=request.user,
                target_model="Course",
                details={"title": title, "price": price}
            )
            messages.success(request, f"Course '{title}' created successfully.")
            return redirect('mainadmin_courses')

    return render(request, 'mainadmin/courses.html', {'courses': courses})


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_settings_view(request):
    """
    Platform Settings: Active LLM Provider, Gemini Free API Key, Model identifiers, Fallback toggles, Repetition thresholds.
    """
    if request.method == 'POST':
        active_provider = request.POST.get('active_provider', 'GEMINI')
        gemini_api_key = request.POST.get('gemini_api_key', '').strip()
        gemini_model = normalize_gemini_model(request.POST.get('gemini_model', DEFAULT_GEMINI_MODEL))
        threshold = request.POST.get('repetition_threshold', '0.75').strip()
        enable_voice = request.POST.get('enable_voice') == 'on'

        eleven_key = request.POST.get('elevenlabs_api_key', '').strip()
        eleven_voice = request.POST.get('elevenlabs_voice_id', 'RXe6OFmxoC0nlSWpuCDy').strip()
        eleven_model = request.POST.get('elevenlabs_model_id', 'eleven_multilingual_v2').strip()

        if 'test_gemini' in request.POST:
            ok, msg = test_gemini_connection(
                gemini_api_key or PlatformSetting.get_setting("GEMINI_API_KEY", ""),
                gemini_model
            )
            if ok:
                messages.success(request, msg)
            else:
                messages.error(request, msg)
            if gemini_api_key:
                PlatformSetting.set_setting("GEMINI_API_KEY", gemini_api_key, "Google Gemini Free API Key")
            PlatformSetting.set_setting("GEMINI_MODEL", gemini_model, "Gemini Model identifier")
            return redirect('mainadmin_settings')

        PlatformSetting.set_setting("ACTIVE_AI_PROVIDER", active_provider, "Active LLM Provider")
        if gemini_api_key:
            PlatformSetting.set_setting("GEMINI_API_KEY", gemini_api_key, "Google Gemini Free API Key")
        PlatformSetting.set_setting("GEMINI_MODEL", gemini_model, "Gemini Model identifier")
        PlatformSetting.set_setting("REPETITION_THRESHOLD", threshold, "Semantic similarity threshold")
        PlatformSetting.set_setting("ENABLE_VOICE", str(enable_voice), "Browser Speech features enabled")
        PlatformSetting.set_setting("ELEVENLABS_API_KEY", eleven_key, "ElevenLabs API Secret Key")
        PlatformSetting.set_setting("ELEVENLABS_VOICE_ID", eleven_voice, "ElevenLabs Custom Voice ID")
        PlatformSetting.set_setting("ELEVENLABS_MODEL_ID", eleven_model, "ElevenLabs Model identifier")

        AuditLog.log_action(
            action="PLATFORM_SETTINGS_UPDATE",
            user=request.user,
            details={"provider": active_provider, "model": gemini_model, "threshold": threshold, "eleven_voice": eleven_voice}
        )
        messages.success(request, "Platform, Gemini Free API, and voice configurations updated successfully.")
        return redirect('mainadmin_settings')

    settings_dict = {
        'active_provider': PlatformSetting.get_setting("ACTIVE_AI_PROVIDER", "GEMINI"),
        'gemini_api_key': PlatformSetting.get_setting("GEMINI_API_KEY", ""),
        'gemini_model': normalize_gemini_model(PlatformSetting.get_setting("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)),
        'repetition_threshold': PlatformSetting.get_setting("REPETITION_THRESHOLD", "0.75"),
        'enable_voice': PlatformSetting.get_setting("ENABLE_VOICE", "True").lower() == 'true',
        'elevenlabs_api_key': PlatformSetting.get_setting("ELEVENLABS_API_KEY", ""),
        'elevenlabs_voice_id': PlatformSetting.get_setting("ELEVENLABS_VOICE_ID", "RXe6OFmxoC0nlSWpuCDy"),
        'elevenlabs_model_id': PlatformSetting.get_setting("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2"),
    }
    return render(request, 'mainadmin/settings.html', {'settings': settings_dict})


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_audit_logs_view(request):
    logs_list = AuditLog.objects.all().select_related('user').order_by('-created_at')

    paginator = Paginator(logs_list, 20)
    page = request.GET.get('page')
    logs = paginator.get_page(page)

    return render(request, 'mainadmin/audit_logs.html', {'logs': logs})


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_course_requests_view(request):
    """
    Manage Course Purchase Requests:
    Displays candidates who requested course access, payment references, and provides
    instant 'Assign' or 'Not Assign' actions.
    """
    status_filter = request.GET.get('status', 'all')
    requests_qs = CourseEnrollment.objects.select_related('user', 'course', 'assigned_by').order_by('-enrolled_at')

    if status_filter in ['pending', 'assigned', 'rejected']:
        requests_qs = requests_qs.filter(status=status_filter)

    pending_count = CourseEnrollment.objects.filter(status='pending').count()
    assigned_count = CourseEnrollment.objects.filter(status='assigned').count()
    rejected_count = CourseEnrollment.objects.filter(status='rejected').count()
    total_count = CourseEnrollment.objects.count()

    paginator = Paginator(requests_qs, 20)
    page = request.GET.get('page')
    course_requests = paginator.get_page(page)

    context = {
        'course_requests': course_requests,
        'status_filter': status_filter,
        'pending_count': pending_count,
        'assigned_count': assigned_count,
        'rejected_count': rejected_count,
        'total_count': total_count,
    }
    return render(request, 'mainadmin/course_requests.html', context)


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_course_request_action_view(request, enrollment_id, action):
    """
    Processes course assignment:
    - 'assign': unlocks course, is_paid=True, initializes lessons, notifies candidate.
    - 'reject': marks as rejected/not assigned, is_paid=False, notifies candidate.
    """
    enrollment = get_object_or_404(CourseEnrollment, id=enrollment_id)

    if action == 'assign':
        enrollment.status = 'assigned'
        enrollment.is_paid = True
        enrollment.assigned_by = request.user
        enrollment.assigned_at = timezone.now()
        enrollment.save()

        # Unlock all course lessons
        for lesson in enrollment.course.lessons.all():
            LessonProgress.objects.get_or_create(enrollment=enrollment, lesson=lesson)

        # Notify the candidate
        Notification.objects.create(
            user=enrollment.user,
            title="Course Access Assigned!",
            message=f"Administrator {request.user.full_name} has assigned and approved your access to '{enrollment.course.title}'. You can now start learning!",
            notification_type="course",
            link=f"/courses/{enrollment.course.slug}/"
        )

        AuditLog.log_action(
            action="COURSE_ASSIGNED",
            user=request.user,
            target_model="CourseEnrollment",
            details={
                "candidate": enrollment.user.email,
                "course": enrollment.course.title,
                "price": str(enrollment.course.price)
            }
        )
        messages.success(request, f"Course '{enrollment.course.title}' has been successfully assigned to {enrollment.user.full_name} ({enrollment.user.email}).")

    elif action == 'reject':
        enrollment.status = 'rejected'
        enrollment.is_paid = False
        enrollment.assigned_by = request.user
        enrollment.assigned_at = timezone.now()
        enrollment.save()

        # Notify the candidate
        Notification.objects.create(
            user=enrollment.user,
            title="Course Request Update",
            message=f"Your purchase request for '{enrollment.course.title}' was marked as Not Assigned by administrator. Please contact support or update your payment details.",
            notification_type="course",
            link=f"/courses/{enrollment.course.slug}/"
        )

        AuditLog.log_action(
            action="COURSE_REJECTED",
            user=request.user,
            target_model="CourseEnrollment",
            details={
                "candidate": enrollment.user.email,
                "course": enrollment.course.title
            }
        )
        messages.warning(request, f"Purchase request for {enrollment.user.full_name} ({enrollment.user.email}) marked as Not Assigned.")

    return redirect('mainadmin_course_requests')


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_demo_interviews_view(request):
    """
    Manage Demo Interviews: Upload YouTube video links, set roles, difficulty,
    key takeaways, questions asked, and publication state.
    """
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        youtube_url = request.POST.get('youtube_url', '').strip()
        role_id = request.POST.get('role', '')
        custom_role_name = request.POST.get('role_name', '').strip()
        difficulty = request.POST.get('difficulty', 'Intermediate')
        duration_minutes = int(request.POST.get('duration_minutes', 25) or 25)
        candidate_level = request.POST.get('candidate_level', 'Mid-Level').strip()
        company_context = request.POST.get('company_context', 'Top Tech Company').strip()
        interviewer_name = request.POST.get('interviewer_name', 'DeviX Senior Interviewer').strip()
        description = request.POST.get('description', '').strip()
        is_published = request.POST.get('is_published') == 'on'
        is_featured = request.POST.get('is_featured') == 'on'

        # Parse takeaways and questions as list from multiline textarea
        takeaways_raw = request.POST.get('key_takeaways', '')
        takeaways = [line.strip().lstrip('•-*1234567890. ') for line in takeaways_raw.splitlines() if line.strip()]

        questions_raw = request.POST.get('sample_questions', '')
        questions = [line.strip().lstrip('•-*1234567890. ') for line in questions_raw.splitlines() if line.strip()]

        role_obj = None
        if role_id:
            role_obj = JobRole.objects.filter(pk=role_id).first()

        if title and youtube_url:
            demo = DemoInterview.objects.create(
                title=title,
                youtube_url=youtube_url,
                role=role_obj,
                role_name=role_obj.name if role_obj else custom_role_name,
                difficulty=difficulty,
                duration_minutes=duration_minutes,
                candidate_level=candidate_level,
                company_context=company_context,
                interviewer_name=interviewer_name,
                description=description,
                key_takeaways=takeaways,
                sample_questions=questions,
                is_published=is_published,
                is_featured=is_featured,
            )
            AuditLog.log_action(
                action="DEMO_INTERVIEW_CREATED",
                user=request.user,
                target_model="DemoInterview",
                details={"title": title, "youtube_url": youtube_url}
            )
            messages.success(request, f"Demo interview '{title}' successfully added with YouTube link!")
            return redirect('mainadmin_demo_interviews')
        else:
            messages.error(request, "Please provide both a Title and a valid YouTube URL.")

    demos = DemoInterview.objects.all().order_by('-created_at')
    roles = JobRole.objects.filter(is_active=True).order_by('name')

    context = {
        'demos': demos,
        'roles': roles,
        'total_demos': demos.count(),
        'published_count': demos.filter(is_published=True).count(),
    }
    return render(request, 'mainadmin/demo_interviews.html', context)


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_demo_interview_edit_view(request, pk):
    """
    Edit existing Demo Interview.
    """
    demo = get_object_or_404(DemoInterview, pk=pk)
    roles = JobRole.objects.filter(is_active=True).order_by('name')

    if request.method == 'POST':
        demo.title = request.POST.get('title', '').strip()
        demo.youtube_url = request.POST.get('youtube_url', '').strip()
        role_id = request.POST.get('role', '')
        if role_id:
            demo.role = JobRole.objects.filter(pk=role_id).first()
            if demo.role:
                demo.role_name = demo.role.name
        else:
            demo.role = None
            demo.role_name = request.POST.get('role_name', '').strip()

        demo.difficulty = request.POST.get('difficulty', 'Intermediate')
        demo.duration_minutes = int(request.POST.get('duration_minutes', 25) or 25)
        demo.candidate_level = request.POST.get('candidate_level', 'Mid-Level').strip()
        demo.company_context = request.POST.get('company_context', 'Top Tech Company').strip()
        demo.interviewer_name = request.POST.get('interviewer_name', 'DeviX Senior Interviewer').strip()
        demo.description = request.POST.get('description', '').strip()
        demo.is_published = request.POST.get('is_published') == 'on'
        demo.is_featured = request.POST.get('is_featured') == 'on'

        takeaways_raw = request.POST.get('key_takeaways', '')
        demo.key_takeaways = [line.strip().lstrip('•-*1234567890. ') for line in takeaways_raw.splitlines() if line.strip()]

        questions_raw = request.POST.get('sample_questions', '')
        demo.sample_questions = [line.strip().lstrip('•-*1234567890. ') for line in questions_raw.splitlines() if line.strip()]

        demo.save()

        AuditLog.log_action(
            action="DEMO_INTERVIEW_UPDATED",
            user=request.user,
            target_model="DemoInterview",
            details={"title": demo.title, "pk": demo.pk}
        )
        messages.success(request, f"Demo interview '{demo.title}' updated successfully.")
        return redirect('mainadmin_demo_interviews')

    context = {
        'demo': demo,
        'roles': roles,
        'takeaways_text': "\n".join(demo.key_takeaways or []),
        'questions_text': "\n".join(demo.sample_questions or []),
    }
    return render(request, 'mainadmin/demo_interview_edit.html', context)


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_demo_interview_delete_view(request, pk):
    """
    Delete a Demo Interview.
    """
    demo = get_object_or_404(DemoInterview, pk=pk)
    title = demo.title
    demo.delete()

    AuditLog.log_action(
        action="DEMO_INTERVIEW_DELETED",
        user=request.user,
        target_model="DemoInterview",
        details={"title": title, "pk": pk}
    )
    messages.info(request, f"Demo interview '{title}' has been removed.")
    return redirect('mainadmin_demo_interviews')


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_quizzes_view(request):
    """
    Admin Quizzes Overview: categories, quizzes count, questions count, recent attempts.
    """
    categories = QuizCategory.objects.annotate(
        quiz_count=Count('quizzes')
    ).order_by('order', 'name')
    quizzes = Quiz.objects.select_related('category').annotate(
        question_count=Count('questions'),
        attempt_count=Count('attempts')
    ).order_by('category__order', 'id')
    recent_attempts = QuizAttempt.objects.select_related('user', 'quiz').order_by('-completed_at')[:10]

    context = {
        'categories': categories,
        'quizzes': quizzes,
        'recent_attempts': recent_attempts,
        'total_quizzes': Quiz.objects.count(),
        'total_questions': QuizQuestion.objects.count(),
        'total_attempts': QuizAttempt.objects.count(),
    }
    return render(request, 'mainadmin/quizzes.html', context)


# ==============================================================================
# ADVERTISEMENTS & ANNOUNCEMENTS MANAGEMENT
# ==============================================================================

@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_ads_view(request):
    """
    Admin control console for Advertisements, Popups, and Announcements.
    Displays analytics, live ads list, and quick actions.
    """
    search_q = request.GET.get('q', '').strip()
    type_filter = request.GET.get('type', '').strip()
    status_filter = request.GET.get('status', '').strip()

    ads = Advertisement.objects.all().order_by('-priority', '-created_at')

    if search_q:
        ads = ads.filter(title__icontains=search_q) | ads.filter(subtitle__icontains=search_q) | ads.filter(content__icontains=search_q)

    if type_filter:
        ads = ads.filter(display_type=type_filter)

    if status_filter == 'active':
        ads = ads.filter(is_active=True)
    elif status_filter == 'paused':
        ads = ads.filter(is_active=False)

    total_ads = Advertisement.objects.count()
    active_ads = Advertisement.objects.filter(is_active=True).count()
    total_impressions = sum(a.impressions_count for a in ads)
    total_clicks = sum(a.clicks_count for a in ads)
    overall_ctr = round((total_clicks / total_impressions * 100), 1) if total_impressions > 0 else 0.0

    context = {
        'ads': ads,
        'search_query': search_q,
        'type_filter': type_filter,
        'status_filter': status_filter,
        'total_ads': total_ads,
        'active_ads': active_ads,
        'total_impressions': total_impressions,
        'total_clicks': total_clicks,
        'overall_ctr': overall_ctr,
    }
    return render(request, 'mainadmin/ads.html', context)


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_ad_create_view(request):
    """
    Create a new Advertisement / Announcement with Banner image and targeting.
    """
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        subtitle = request.POST.get('subtitle', '').strip()
        content = request.POST.get('content', '').strip()
        display_type = request.POST.get('display_type', 'both')
        badge_text = request.POST.get('badge_text', 'SPECIAL OFFER').strip()
        badge_color = request.POST.get('badge_color', 'gold')
        image = request.FILES.get('image')
        image_url_fallback = request.POST.get('image_url_fallback', '').strip()
        cta_text = request.POST.get('cta_text', 'Learn More').strip()
        cta_url = request.POST.get('cta_url', '/courses/').strip()
        open_in_new_tab = bool(request.POST.get('open_in_new_tab'))
        target_audience = request.POST.get('target_audience', 'all')
        page_target = request.POST.get('page_target', 'all')
        is_active = bool(request.POST.get('is_active'))
        priority = int(request.POST.get('priority', 1) or 1)
        show_once_per_session = bool(request.POST.get('show_once_per_session'))
        popup_delay_seconds = int(request.POST.get('popup_delay_seconds', 2) or 2)
        broadcast_now = bool(request.POST.get('broadcast_to_notifications'))

        if title and content:
            ad = Advertisement.objects.create(
                title=title,
                subtitle=subtitle,
                content=content,
                display_type=display_type,
                badge_text=badge_text,
                badge_color=badge_color,
                image=image,
                image_url_fallback=image_url_fallback,
                cta_text=cta_text,
                cta_url=cta_url,
                open_in_new_tab=open_in_new_tab,
                target_audience=target_audience,
                page_target=page_target,
                is_active=is_active,
                priority=priority,
                show_once_per_session=show_once_per_session,
                popup_delay_seconds=popup_delay_seconds,
                broadcast_to_notifications=broadcast_now,
            )

            # Auto-broadcast to notifications if requested
            if broadcast_now and is_active:
                sent_count = ad.broadcast_notification_to_users()
                messages.success(request, f"Advertisement '{title}' created and broadcasted to {sent_count} candidates!")
            else:
                messages.success(request, f"Advertisement '{title}' created successfully.")

            AuditLog.log_action(
                action="AD_CREATED",
                user=request.user,
                target_model="Advertisement",
                details={"title": ad.title, "display_type": ad.display_type, "pk": ad.pk}
            )
            return redirect('mainadmin_ads')
        else:
            messages.error(request, "Please provide both Ad Title and Description.")

    context = {
        'action': 'Create',
    }
    return render(request, 'mainadmin/ad_form.html', context)


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_ad_edit_view(request, pk):
    """
    Edit an existing Advertisement / Announcement.
    """
    ad = get_object_or_404(Advertisement, pk=pk)

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        subtitle = request.POST.get('subtitle', '').strip()
        content = request.POST.get('content', '').strip()
        display_type = request.POST.get('display_type', 'both')
        badge_text = request.POST.get('badge_text', 'SPECIAL OFFER').strip()
        badge_color = request.POST.get('badge_color', 'gold')
        image = request.FILES.get('image')
        image_url_fallback = request.POST.get('image_url_fallback', '').strip()
        cta_text = request.POST.get('cta_text', 'Learn More').strip()
        cta_url = request.POST.get('cta_url', '/courses/').strip()
        open_in_new_tab = bool(request.POST.get('open_in_new_tab'))
        target_audience = request.POST.get('target_audience', 'all')
        page_target = request.POST.get('page_target', 'all')
        is_active = bool(request.POST.get('is_active'))
        priority = int(request.POST.get('priority', 1) or 1)
        show_once_per_session = bool(request.POST.get('show_once_per_session'))
        popup_delay_seconds = int(request.POST.get('popup_delay_seconds', 2) or 2)
        broadcast_now = bool(request.POST.get('broadcast_to_notifications'))

        if title and content:
            ad.title = title
            ad.subtitle = subtitle
            ad.content = content
            ad.display_type = display_type
            ad.badge_text = badge_text
            ad.badge_color = badge_color
            if image:
                ad.image = image
            ad.image_url_fallback = image_url_fallback
            ad.cta_text = cta_text
            ad.cta_url = cta_url
            ad.open_in_new_tab = open_in_new_tab
            ad.target_audience = target_audience
            ad.page_target = page_target
            ad.is_active = is_active
            ad.priority = priority
            ad.show_once_per_session = show_once_per_session
            ad.popup_delay_seconds = popup_delay_seconds
            ad.broadcast_to_notifications = broadcast_now
            ad.save()

            if broadcast_now and not ad.notification_sent and is_active:
                sent_count = ad.broadcast_notification_to_users()
                messages.success(request, f"Ad '{title}' updated and broadcasted to {sent_count} users!")
            else:
                messages.success(request, f"Advertisement '{title}' updated successfully.")

            AuditLog.log_action(
                action="AD_UPDATED",
                user=request.user,
                target_model="Advertisement",
                details={"title": ad.title, "pk": ad.pk}
            )
            return redirect('mainadmin_ads')
        else:
            messages.error(request, "Please provide both Ad Title and Description.")

    context = {
        'ad': ad,
        'action': 'Edit',
    }
    return render(request, 'mainadmin/ad_form.html', context)


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_ad_delete_view(request, pk):
    """
    Delete an Advertisement.
    """
    ad = get_object_or_404(Advertisement, pk=pk)
    title = ad.title
    ad.delete()

    AuditLog.log_action(
        action="AD_DELETED",
        user=request.user,
        target_model="Advertisement",
        details={"title": title, "pk": pk}
    )
    messages.info(request, f"Advertisement '{title}' has been deleted.")
    return redirect('mainadmin_ads')


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_ad_toggle_view(request, pk):
    """
    Toggle an Advertisement between Active and Paused.
    """
    ad = get_object_or_404(Advertisement, pk=pk)
    ad.is_active = not ad.is_active
    ad.save(update_fields=['is_active'])

    status_str = "Activated" if ad.is_active else "Paused"
    messages.success(request, f"Advertisement '{ad.title}' is now {status_str}.")
    return redirect('mainadmin_ads')


@user_passes_test(is_staff_check, login_url='/mainadmin/login/')
def admin_ad_broadcast_view(request, pk):
    """
    Manual one-click trigger to broadcast ad announcement to all candidates.
    """
    ad = get_object_or_404(Advertisement, pk=pk)
    sent_count = ad.broadcast_notification_to_users()
    messages.success(request, f"Successfully broadcasted notification for '{ad.title}' to {sent_count} candidate inboxes!")
    return redirect('mainadmin_ads')


