from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse, Http404, HttpResponseBadRequest
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.core.paginator import Paginator
from django.core.cache import cache
import json
import hashlib
import requests
import logging
import os

logger = logging.getLogger(__name__)

from question_bank.models import JobRole, Skill, Question
from django.db.models import Q
from .models import (
    InterviewConfiguration, InterviewSession, InterviewSection,
    InterviewQuestion, CandidateAnswer, AnswerEvaluation, InterviewReport,
    DemoInterview
)
from .forms import InterviewConfigurationForm
from .report_generator import compile_interview_report, generate_pdf_report_bytes
from ai_engine.adaptive import AdaptiveInterviewEngine
from ai_engine.providers import AIProviderFactory
from ai_engine.models import PlatformSetting
from ai_engine.gemini_client import get_gemini_api_key
from ai_engine.resume_parser import extract_text_from_uploaded_file, serialize_saved_resume
from resumes.models import Resume
from accounts.models import UserProfile
from notifications.models import Notification


@login_required
def interview_setup_view(request):
    """
    5-Step Wizard for Interview Configuration:
    Category -> Department & Job Role -> Role-Matched Skills -> Preferences, Resume & Voice -> Launch
    """
    technical_roles = list(JobRole.objects.filter(is_active=True, category='technical').prefetch_related('skills').order_by('department', 'name'))
    non_technical_roles = list(JobRole.objects.filter(is_active=True, category='non_technical').prefetch_related('skills').order_by('department', 'name'))
    mixed_roles = list(JobRole.objects.filter(is_active=True, category='mixed').prefetch_related('skills').order_by('department', 'name'))
    all_skills = list(Skill.objects.filter(is_active=True).order_by('department', 'name'))

    tech_departments = sorted({r.department for r in technical_roles if r.department})
    non_tech_departments = sorted({r.department for r in non_technical_roles if r.department})

    # Map role ID -> list of mapped skill IDs for instant frontend skill matching
    role_skill_map = {}
    for r in technical_roles + non_technical_roles + mixed_roles:
        role_skill_map[str(r.id)] = list(r.skills.values_list('id', flat=True))

    saved_resumes = Resume.objects.filter(user=request.user).order_by('-updated_at')
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    has_gemini_configured = bool(get_gemini_api_key(user=request.user))

    selected_role_id = request.GET.get('role')
    selected_category = request.GET.get('category', 'technical')

    if request.method == 'POST':
        category = request.POST.get('category', 'technical')
        role_id = request.POST.get('job_role')
        skill_ids = request.POST.getlist('skills')
        experience_level = request.POST.get('experience_level', 'fresher')
        difficulty = request.POST.get('difficulty', 'intermediate')
        language = request.POST.get('language', 'en')
        duration_minutes = int(request.POST.get('duration_minutes', 30))
        project_details = request.POST.get('project_details', '').strip()
        target_company = request.POST.get('target_company', '').strip()
        resume_file = request.FILES.get('resume_file')
        selected_resume_id = request.POST.get('selected_resume_id', '').strip()
        use_profile_resume = request.POST.get('use_profile_resume') == 'on'
        personal_gemini_key = request.POST.get('personal_gemini_key', '').strip()

        job_role = get_object_or_404(JobRole, id=role_id)
        if not skill_ids:
            # Auto-fallback to role's mapped skills if somehow unchecked
            mapped = list(job_role.skills.values_list('id', flat=True)[:4])
            if mapped:
                skill_ids = mapped
            else:
                messages.error(request, "Please select at least one skill to practice.")
                return redirect('interview_setup')

        # Save optional personal Gemini Free API key if user supplied one
        if personal_gemini_key and len(personal_gemini_key) > 15:
            profile.gemini_api_key = personal_gemini_key
            profile.save(update_fields=['gemini_api_key'])

        selected_resume_obj = None
        extracted_resume_text = ""

        if selected_resume_id and selected_resume_id.isdigit():
            selected_resume_obj = Resume.objects.filter(id=int(selected_resume_id), user=request.user).first()
            if selected_resume_obj:
                extracted_resume_text = serialize_saved_resume(selected_resume_obj)

        if resume_file:
            import os
            ext = os.path.splitext(resume_file.name)[1].lower()
            if ext not in {'.pdf', '.doc', '.docx', '.txt'}:
                messages.error(request, "Invalid resume file format. Only PDF, DOC, DOCX, or TXT files are allowed.")
                return redirect('interview_setup')
            if resume_file.size > 5 * 1024 * 1024:
                messages.error(request, "Resume file exceeds the 5 MB upload limit.")
                return redirect('interview_setup')
            uploaded_text = extract_text_from_uploaded_file(resume_file)
            if uploaded_text:
                extracted_resume_text = f"{extracted_resume_text}\n\n{uploaded_text}".strip()
        elif not extracted_resume_text and use_profile_resume and profile.resume:
            extracted_resume_text = extract_text_from_uploaded_file(profile.resume)

        config = InterviewConfiguration.objects.create(
            user=request.user,
            category=category,
            job_role=job_role,
            experience_level=experience_level,
            difficulty=difficulty,
            language=language,
            duration_minutes=duration_minutes,
            project_details=project_details,
            target_company=target_company,
            resume_file=resume_file,
            selected_resume=selected_resume_obj,
            resume_text=extracted_resume_text[:6000]
        )
        config.skills.set(skill_ids)

        # Save selected female voice persona to user profile (before starting interview)
        voice_persona = request.POST.get('voice_persona', 'ananya')
        persona_configs = {
            'ananya': ('ananya', 1.22, 0.92),
            'priya': ('priya', 1.28, 0.98),
            'heera': ('heera', 1.15, 0.94),
            'kavya': ('kavya', 1.10, 0.88),
            'aria': ('aria', 1.20, 0.95),
        }
        if voice_persona in persona_configs:
            p_label, p_pitch, p_speed = persona_configs[voice_persona]
            profile.preferred_voice = p_label
            profile.voice_pitch = p_pitch
            profile.voice_speed = p_speed
            profile.save()

        # Create session and generate adaptive Gemini / Role-Skill-Resume plan
        session = InterviewSession.objects.create(
            user=request.user,
            configuration=config,
            status='in_progress',
            start_time=timezone.now()
        )

        AdaptiveInterviewEngine.generate_interview_plan(session)

        Notification.objects.create(
            user=request.user,
            title="Interview Started",
            message=f"Live mock interview #{session.id} for {job_role.name} has begun.",
            notification_type="interview",
            link=f"/interview/{session.id}/"
        )

        return redirect('interview_room', session_id=session.id)

    context = {
        'technical_roles': technical_roles,
        'non_technical_roles': non_technical_roles,
        'mixed_roles': mixed_roles,
        'tech_departments': tech_departments,
        'non_tech_departments': non_tech_departments,
        'all_skills': all_skills,
        'role_skill_map_json': json.dumps(role_skill_map),
        'saved_resumes': saved_resumes,
        'profile': profile,
        'has_gemini_configured': has_gemini_configured,
        'selected_role_id': int(selected_role_id) if (selected_role_id and selected_role_id.isdigit()) else None,
        'selected_category': selected_category,
    }
    return render(request, 'interviews/interview_setup.html', context)


@login_required
def interview_room_view(request, session_id):
    """
    DeviX Conversational AI Voice Room.
    Handles spoken questions, voice synthesis, speech recognition, live transcript,
    and coding sandbox.
    """
    session = get_object_or_404(InterviewSession, id=session_id)
    if session.user != request.user and not request.user.is_staff:
        messages.error(request, "Unauthorized access to interview session.")
        return redirect('dashboard')

    if session.status == 'completed':
        return redirect('interview_report', session_id=session.id)

    total_questions = session.questions.count()
    candidate_profile_pic = None
    if hasattr(request.user, 'profile') and request.user.profile.profile_picture:
        try:
            candidate_profile_pic = request.user.profile.profile_picture.url
        except Exception:
            candidate_profile_pic = None

    context = {
        'session': session,
        'config': session.configuration,
        'total_questions': total_questions,
        'candidate_name': request.user.full_name,
        'candidate_profile_pic': candidate_profile_pic,
    }
    return render(request, 'interviews/interview_room.html', context)


@login_required
def api_interview_question_detail(request, session_id):
    """
    REST endpoint returning current interview question details for the voice room.
    """
    session = get_object_or_404(InterviewSession, id=session_id, user=request.user)
    current_q = session.questions.filter(status='current').first()

    if not current_q:
        current_q = session.questions.filter(status='pending').first()
        if current_q:
            current_q.status = 'current'
            current_q.save()
        else:
            # All questions answered or skipped
            report = compile_interview_report(session)
            return JsonResponse({'completed': True, 'report_url': f"/interview/{session.id}/report/"})

    total_q = session.questions.count()
    answered_q = session.questions.filter(status='answered').count()

    return JsonResponse({
        'completed': False,
        'question': {
            'id': current_q.id,
            'order': current_q.order,
            'section_name': current_q.section.name,
            'section_type': current_q.section.section_type,
            'text': current_q.question_text,
            'type': current_q.question_type,
            'starter_code': current_q.starter_code,
            'selected_reason': current_q.selected_reason,
            'total_questions': total_q,
            'current_index': current_q.order,
            'progress_percent': round((answered_q / total_q) * 100, 1) if total_q else 0,
        }
    })


@login_required
@require_POST
def api_submit_answer(request, session_id):
    """
    REST endpoint for submitting candidate answer (spoken transcript or typed/code).
    Evaluates answer via AIProviderFactory, advances question, returns immediate feedback.
    """
    session = get_object_or_404(InterviewSession, id=session_id, user=request.user)
    try:
        data = json.loads(request.body)
    except Exception:
        data = request.POST

    question_id = data.get('question_id')
    answer_text = (data.get('answer_text') or '').strip()
    code_submission = (data.get('code_submission') or '').strip()
    duration_sec = int(data.get('duration_seconds', 0))

    iq = get_object_or_404(InterviewQuestion, id=question_id, session=session)

    # Combine spoken and code text if applicable
    combined_answer = answer_text
    if code_submission:
        combined_answer = f"{answer_text}\n[Code Submission]:\n{code_submission}" if answer_text else code_submission

    candidate_answer, _ = CandidateAnswer.objects.update_or_create(
        interview_question=iq,
        defaults={
            'answer_text': combined_answer,
            'code_submission': code_submission,
            'duration_seconds': duration_sec
        }
    )

    # Evaluate using AI Provider Factory with full role/skills/resume context
    cfg = session.configuration
    interview_context = {
        'role_name': cfg.job_role.name if cfg.job_role else 'Candidate',
        'role_category': cfg.job_role.category if cfg.job_role else cfg.category,
        'selected_skills': list(cfg.skills.values_list('name', flat=True)),
        'resume_text': cfg.resume_text or cfg.project_details or '',
        'language': cfg.language,
    }
    eval_result = AIProviderFactory.evaluate(
        user=request.user,
        session_id=session.id,
        question_text=iq.question_text,
        candidate_answer=combined_answer,
        expected_answer=iq.expected_answer,
        rubric_json=iq.rubric_json,
        question_type=iq.question_type,
        interview_context=interview_context,
    )

    AnswerEvaluation.objects.update_or_create(
        candidate_answer=candidate_answer,
        defaults={
            'score': eval_result.get('score', 0.0),
            'technical_score': eval_result.get('technical_score', 0.0),
            'communication_score': eval_result.get('communication_score', 0.0),
            'problem_solving_score': eval_result.get('problem_solving_score', 0.0),
            'correct_points': eval_result.get('correct_points', []),
            'missing_concepts': eval_result.get('missing_concepts', []),
            'incorrect_statements': eval_result.get('incorrect_statements', []),
            'improvement_suggestions': eval_result.get('improvement_suggestions', []),
            'feedback': eval_result.get('feedback', ''),
            'model_answer': eval_result.get('model_answer', ''),
            'follow_up_suggestion': eval_result.get('follow_up_suggestion', ''),
            'provider_used': eval_result.get('provider_used', 'RULE_BASED'),
        }
    )

    iq.status = 'answered'
    iq.save()

    # Find next question
    next_q = session.questions.filter(status='pending').first()
    if next_q:
        next_q.status = 'current'
        next_q.save()
        is_completed = False
        report_url = None
    else:
        is_completed = True
        compile_interview_report(session)
        report_url = f"/interview/{session.id}/report/"

    return JsonResponse({
        'success': True,
        'evaluation': eval_result,
        'is_completed': is_completed,
        'report_url': report_url,
    })


@login_required
@require_POST
def api_skip_question(request, session_id):
    """
    Skip current question and advance to next.
    """
    session = get_object_or_404(InterviewSession, id=session_id, user=request.user)
    try:
        data = json.loads(request.body)
        question_id = data.get('question_id')
    except Exception:
        question_id = request.POST.get('question_id')

    iq = get_object_or_404(InterviewQuestion, id=question_id, session=session)
    iq.status = 'skipped'
    iq.save()

    next_q = session.questions.filter(status='pending').first()
    if next_q:
        next_q.status = 'current'
        next_q.save()
        return JsonResponse({'success': True, 'completed': False})
    else:
        compile_interview_report(session)
        return JsonResponse({'success': True, 'completed': True, 'report_url': f"/interview/{session.id}/report/"})


@login_required
def finish_interview_view(request, session_id):
    """
    Direct endpoint for ending/completing an interview session.
    Compiles report and redirects to the detailed interview report page.
    """
    session = get_object_or_404(InterviewSession, id=session_id)
    if session.user != request.user and not request.user.is_staff:
        messages.error(request, "Unauthorized access to interview session.")
        return redirect('dashboard')

    compile_interview_report(session)
    return redirect('interview_report', session_id=session.id)


@login_required
@require_POST
def api_finish_interview(request, session_id):
    """
    Early termination / finalization requested by candidate via AJAX.
    """
    session = get_object_or_404(InterviewSession, id=session_id, user=request.user)
    compile_interview_report(session)
    return JsonResponse({'success': True, 'report_url': f"/interview/{session.id}/report/"})


@login_required
def interview_report_view(request, session_id):
    """
    Detailed final performance report:
    - Score breakdown, section scores, readiness outcome
    - Strongest and weakest skills
    - Question-by-question transcripts with model answers
    - AI improvement plan & course recommendations
    """
    session = get_object_or_404(InterviewSession, id=session_id)
    if session.user != request.user and not request.user.is_staff:
        messages.error(request, "Access denied to interview report.")
        return redirect('dashboard')

    report = getattr(session, 'report', None)
    if not report or session.status != 'completed':
        report = compile_interview_report(session)

    evaluations = AnswerEvaluation.objects.filter(
        candidate_answer__interview_question__session=session
    ).select_related('candidate_answer__interview_question__section')

    sections = session.sections.all().order_by('order')

    # Prepare detailed section-wise question and answer breakdown
    sections_data = []
    for sec in sections:
        sec_evals = evaluations.filter(candidate_answer__interview_question__section=sec).order_by('candidate_answer__interview_question__order')
        sections_data.append({
            'section': sec,
            'evaluations': sec_evals,
            'count': sec_evals.count(),
            'score': sec.score,
            'passed': sec.score >= 85.0,
        })

    is_selected = report.overall_score >= 85.0

    context = {
        'session': session,
        'report': report,
        'evaluations': evaluations,
        'sections': sections,
        'sections_data': sections_data,
        'is_selected': is_selected,
    }
    return render(request, 'interviews/interview_report.html', context)


@login_required
def interview_download_pdf(request, session_id):
    """
    Generate and stream ReportLab PDF report.
    """
    session = get_object_or_404(InterviewSession, id=session_id)
    if session.user != request.user and not request.user.is_staff:
        raise Http404("Report not found.")

    pdf_data = generate_pdf_report_bytes(session)
    response = HttpResponse(pdf_data, content_type='application/pdf')
    filename = f"DeviX_Report_Session_{session.id}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@login_required
def interview_history_view(request):
    """
    Paginated list of all candidate past interviews with search/filters.
    """
    sessions_list = InterviewSession.objects.filter(user=request.user).select_related(
        'configuration__job_role'
    ).order_by('-created_at')

    # Filters
    role_filter = request.GET.get('role')
    if role_filter:
        sessions_list = sessions_list.filter(configuration__job_role_id=role_filter)

    paginator = Paginator(sessions_list, 10)
    page_number = request.GET.get('page')
    sessions = paginator.get_page(page_number)

    all_roles = JobRole.objects.filter(is_active=True)

    context = {
        'sessions': sessions,
        'all_roles': all_roles,
        'selected_role': int(role_filter) if (role_filter and role_filter.isdigit()) else None,
    }
    return render(request, 'interviews/interview_history.html', context)


@login_required
@require_POST
def interview_delete_view(request, session_id):
    """
    Candidate deletes an interview session record.
    """
    session = get_object_or_404(InterviewSession, id=session_id, user=request.user)
    session.delete()
    messages.success(request, f"Interview #{session_id} record deleted successfully.")
    return redirect('interview_history')


def synthesize_edge_tts(text, voice_name="en-IN-NeerjaExpressiveNeural"):
    """
    Synthesizes high-definition neural speech using Microsoft's studio neural voices.
    Default voice: en-IN-NeerjaExpressiveNeural (natural, soft Indian female voice).
    """
    import asyncio
    async def _communicate(target_voice):
        import edge_tts
        communicate = edge_tts.Communicate(text, target_voice)
        buffer = bytearray()
        async for chunk in communicate.stream():
            if chunk.get("type") == "audio":
                buffer.extend(chunk.get("data", b""))
        return bytes(buffer)

    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(_communicate(voice_name))
        finally:
            loop.close()
    except Exception as e:
        logger.warning(f"Edge TTS synthesis error ({voice_name}): {e}")
        if voice_name != "en-IN-NeerjaNeural":
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    return loop.run_until_complete(_communicate("en-IN-NeerjaNeural"))
                finally:
                    loop.close()
            except Exception as e2:
                logger.warning(f"Edge TTS fallback error: {e2}")
        return None


def api_interview_tts(request):
    """
    High-Definition Voice Synthesizer.
    Priority 1: ElevenLabs AI Voice (if valid API key is configured).
    Priority 2: Microsoft Edge Neural Studio Voices (en-IN-NeerjaExpressiveNeural: warm, natural Indian girl voice).
    Priority 3: Google Indian English HD TTS stream fallback.
    Caches generated audio in memory/cache for lightning-fast sub-millisecond replay.
    """
    text = request.GET.get('text', '').strip()
    if not text:
        return HttpResponseBadRequest("Missing text parameter.")

    if len(text) > 1000:
        text = text[:1000]

    voice_param = (request.GET.get('voice') or '').lower().strip()
    voice_map = {
        'ananya': 'en-IN-NeerjaExpressiveNeural',
        'priya': 'en-IN-NeerjaExpressiveNeural',
        'heera': 'en-IN-NeerjaNeural',
        'kavya': 'en-IN-NeerjaNeural',
        'aria': 'en-US-JennyNeural',
    }
    edge_voice = voice_map.get(voice_param, 'en-IN-NeerjaExpressiveNeural')

    eleven_key = os.getenv('ELEVENLABS_API_KEY') or PlatformSetting.get_setting('ELEVENLABS_API_KEY', '')
    eleven_voice = os.getenv('ELEVENLABS_VOICE_ID') or PlatformSetting.get_setting('ELEVENLABS_VOICE_ID', 'RXe6OFmxoC0nlSWpuCDy')
    eleven_model = os.getenv('ELEVENLABS_MODEL_ID') or PlatformSetting.get_setting('ELEVENLABS_MODEL_ID', 'eleven_multilingual_v2')

    cache_key = f"devix_tts_v5_{edge_voice}_{hashlib.md5(text.encode('utf-8')).hexdigest()}"
    cached_audio = cache.get(cache_key)
    if cached_audio:
        return HttpResponse(cached_audio, content_type='audio/mpeg')

    # 1. ElevenLabs Voice Synthesizer (Studio Quality Custom Voice if key is valid)
    eleven_invalid_cache_key = f"eleven_key_invalid_{hashlib.md5(eleven_key.encode('utf-8')).hexdigest()}" if eleven_key else None
    if eleven_key and len(eleven_key) > 10 and not cache.get(eleven_invalid_cache_key):
        try:
            el_url = f"https://api.elevenlabs.io/v1/text-to-speech/{eleven_voice}"
            el_headers = {
                'xi-api-key': eleven_key,
                'Content-Type': 'application/json',
                'Accept': 'audio/mpeg'
            }
            el_payload = {
                "text": text,
                "model_id": eleven_model,
                "voice_settings": {
                    "stability": 0.5,
                    "similarity_boost": 0.8,
                    "use_speaker_boost": True
                }
            }
            el_res = requests.post(el_url, json=el_payload, headers=el_headers, timeout=5)
            if el_res.status_code == 200 and len(el_res.content) > 500:
                cache.set(cache_key, el_res.content, timeout=86400 * 7)
                return HttpResponse(el_res.content, content_type='audio/mpeg')
            elif el_res.status_code in (401, 403):
                logger.warning(f"ElevenLabs TTS returned {el_res.status_code} (Unauthorized). Caching invalid status to avoid latency.")
                cache.set(eleven_invalid_cache_key, True, timeout=1800)
            else:
                logger.warning(f"ElevenLabs TTS returned status {el_res.status_code}")
        except Exception as e:
            logger.warning(f"ElevenLabs synthesis error, falling back to neural Edge TTS: {e}")

    # 2. Microsoft Studio Neural Indian Voice (en-IN-NeerjaExpressiveNeural / en-IN-NeerjaNeural)
    try:
        edge_audio = synthesize_edge_tts(text, voice_name=edge_voice)
        if edge_audio and len(edge_audio) > 500:
            cache.set(cache_key, edge_audio, timeout=86400 * 7)
            return HttpResponse(edge_audio, content_type='audio/mpeg')
    except Exception as e:
        logger.warning(f"Edge TTS failed, proceeding to fallback: {e}")

    # 3. Resilient Fallback: Google Indian English HD TTS Engine
    try:
        words = text.split()
        chunks = []
        current = []
        current_len = 0
        for w in words:
            if current_len + len(w) + 1 > 160:
                chunks.append(' '.join(current))
                current = [w]
                current_len = len(w)
            else:
                current.append(w)
                current_len += len(w) + 1
        if current:
            chunks.append(' '.join(current))

        full_audio = bytearray()
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': 'https://translate.google.com/'
        }

        for chunk in chunks:
            res = requests.get(
                'https://translate.google.com/translate_tts',
                params={'ie': 'UTF-8', 'tl': 'en-IN', 'client': 'tw-ob', 'q': chunk},
                headers=headers,
                timeout=6
            )
            if res.status_code == 200:
                full_audio.extend(res.content)
            else:
                raise Exception(f"TTS provider returned status {res.status_code}")

        audio_bytes = bytes(full_audio)
        if audio_bytes:
            cache.set(cache_key, audio_bytes, timeout=86400)
            return HttpResponse(audio_bytes, content_type='audio/mpeg')

    except Exception as e:
        logger.warning(f"Server-side Indian TTS synthesis failed: {e}")

    return HttpResponse("TTS unavailable", status=503)


def demo_interviews_list_view(request):
    """
    Candidate Gallery for watching YouTube Demo Interviews.
    Filterable by Job Role, Difficulty, and Search Keyword.
    """
    role_filter = request.GET.get('role', '').strip()
    difficulty_filter = request.GET.get('difficulty', '').strip()
    search_query = request.GET.get('q', '').strip()

    demos = DemoInterview.objects.filter(is_published=True)

    if role_filter:
        demos = demos.filter(Q(role__slug=role_filter) | Q(role_name__icontains=role_filter))
    if difficulty_filter:
        demos = demos.filter(difficulty=difficulty_filter)
    if search_query:
        demos = demos.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(role_name__icontains=search_query)
        )

    roles = JobRole.objects.filter(is_active=True)
    featured_demos = DemoInterview.objects.filter(is_published=True, is_featured=True)[:3]

    context = {
        'demos': demos,
        'roles': roles,
        'featured_demos': featured_demos,
        'selected_role': role_filter,
        'selected_difficulty': difficulty_filter,
        'search_query': search_query,
    }
    return render(request, 'interviews/demo_interviews_list.html', context)


def demo_interview_detail_view(request, pk=None, slug=None):
    """
    Dedicated watch page for a specific YouTube Demo Interview:
    - 16:9 embedded video player
    - Interviewer notes, key takeaways & sample questions
    - Related mock interviews & CTA to practice live
    """
    if pk:
        demo = get_object_or_404(DemoInterview, pk=pk, is_published=True)
    else:
        demo = get_object_or_404(DemoInterview, slug=slug, is_published=True)

    demo.views_count += 1
    demo.save(update_fields=['views_count'])

    related_demos = DemoInterview.objects.filter(is_published=True).exclude(pk=demo.pk)[:4]

    context = {
        'demo': demo,
        'related_demos': related_demos,
    }
    return render(request, 'interviews/demo_interview_detail.html', context)


