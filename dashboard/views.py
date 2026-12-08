from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Max, Count
from interviews.models import InterviewSession, InterviewSection, AnswerEvaluation
from progress.models import SkillPerformance
from courses.models import Course, CourseEnrollment
from notifications.models import Notification
from ai_engine.adaptive import AdaptiveInterviewEngine


@login_required
def dashboard_view(request):
    """
    Student Dashboard with live database-driven statistics and Chart.js visuals.
    """
    user = request.user
    interviews = InterviewSession.objects.filter(user=user)
    completed_interviews = interviews.filter(status='completed').order_by('created_at')

    total_count = interviews.count()
    completed_count = completed_interviews.count()

    # Metrics
    if completed_count > 0:
        latest_interview = completed_interviews.last()
        latest_score = latest_interview.total_score
        avg_score = round(completed_interviews.aggregate(Avg('total_score'))['total_score__avg'] or 0.0, 1)
        best_score = round(completed_interviews.aggregate(Max('total_score'))['total_score__max'] or 0.0, 1)
        completion_rate = round((completed_count / total_count) * 100, 1) if total_count else 0.0
    else:
        latest_score = 0.0
        avg_score = 0.0
        best_score = 0.0
        completion_rate = 0.0

    # Progress Over Time (Chart Data)
    chart_dates = []
    chart_scores = []
    for s in completed_interviews[:8]:
        chart_dates.append(s.created_at.strftime("%b %d"))
        chart_scores.append(round(s.total_score, 1))

    # Skill Performance (Radar Chart Data)
    skill_perfs = SkillPerformance.objects.filter(user=user).values(
        'skill__name'
    ).annotate(avg_score=Avg('score')).order_by('-avg_score')

    skill_labels = [sp['skill__name'] for sp in skill_perfs[:6]]
    skill_scores = [round(sp['avg_score'], 1) for sp in skill_perfs[:6]]

    # Strongest vs Weakest Skills
    strongest_skills = [sp['skill__name'] for sp in skill_perfs if sp['avg_score'] >= 70][:3]
    weakest_skills = [sp['skill__name'] for sp in skill_perfs if sp['avg_score'] < 65][:3]

    # Adaptive Memory & Past History Analysis
    target_role = getattr(user.profile, 'target_role', None) if hasattr(user, 'profile') else None
    history_analysis = AdaptiveInterviewEngine.analyze_candidate_history(user, target_role, [])
    mastered_count = len(history_analysis.get('mastered_ids', set())) + len(history_analysis.get('mastered_texts', set()))
    weak_topics_list = history_analysis.get('weak_topics', [])
    recently_asked_count = len(history_analysis.get('recently_asked_ids', set()))

    # Recent Interviews
    recent_interviews = interviews.order_by('-created_at')[:5]

    # Recommended Courses
    recommended_courses = Course.objects.filter(is_published=True)[:3]

    # Recent Notifications
    recent_notifications = Notification.objects.filter(user=user).order_by('-created_at')[:4]

    # Recommended Practice Topics
    if weak_topics_list:
        recommended_topics = [f"Reinforce: {t}" for t in weak_topics_list[:3]]
    elif weakest_skills:
        recommended_topics = [f"Master {w} concepts and edge cases" for w in weakest_skills]
    else:
        recommended_topics = [
            "Data structures and algorithmic time complexity",
            "System design and high availability",
            "Behavioral conflict resolution and leadership"
        ]

    context = {
        'total_interviews': total_count,
        'completed_interviews': completed_count,
        'latest_score': latest_score,
        'avg_score': avg_score,
        'best_score': best_score,
        'completion_rate': completion_rate,
        'chart_dates_json': chart_dates,
        'chart_scores_json': chart_scores,
        'skill_labels_json': skill_labels,
        'skill_scores_json': skill_scores,
        'strongest_skills': strongest_skills,
        'weakest_skills': weakest_skills,
        'mastered_questions_count': mastered_count,
        'weak_topics_list': weak_topics_list,
        'recently_asked_count': recently_asked_count,
        'target_role_name': target_role.name if target_role else "Software Professional",
        'recent_interviews': recent_interviews,
        'recommended_courses': recommended_courses,
        'recent_notifications': recent_notifications,
        'recommended_topics': recommended_topics,
    }
    return render(request, 'dashboard/dashboard.html', context)


@login_required
def performance_view(request):
    """
    Dedicated Performance Analytics Page.
    """
    user = request.user
    completed_interviews = InterviewSession.objects.filter(user=user, status='completed').order_by('created_at')

    # Overall score over time
    score_history_labels = [s.created_at.strftime("%b %d") for s in completed_interviews]
    score_history_data = [round(s.total_score, 1) for s in completed_interviews]

    # Section-wise performance
    sections_agg = InterviewSection.objects.filter(
        session__user=user, session__status='completed'
    ).values('section_type', 'name').annotate(avg_score=Avg('score'))

    section_labels = [sec['name'] for sec in sections_agg]
    section_scores = [round(sec['avg_score'], 1) for sec in sections_agg]

    # Technical vs Behavioral
    tech_avg = InterviewSection.objects.filter(
        session__user=user, session__status='completed', section_type__in=['technical', 'practical']
    ).aggregate(Avg('score'))['score__avg'] or 0.0

    hr_avg = InterviewSection.objects.filter(
        session__user=user, session__status='completed', section_type__in=['hr', 'behavioral']
    ).aggregate(Avg('score'))['score__avg'] or 0.0

    # Skill-wise breakdown
    skill_breakdown = SkillPerformance.objects.filter(user=user).values(
        'skill__name'
    ).annotate(avg_score=Avg('score'), count=Count('id')).order_by('-avg_score')

    # AI Improvement Plan
    weak_skills = [sb['skill__name'] for sb in skill_breakdown if sb['avg_score'] < 65]
    if weak_skills:
        ai_plan = f"Based on your latest mock sessions, your fundamentals in {', '.join(weak_skills[:2])} need reinforcement. Focus on reviewing core definitions, writing clean code examples, and practicing structured explanations."
    else:
        ai_plan = "You are demonstrating consistent high performance across your targeted topics! To level up, challenge yourself with advanced difficulty mocks and timed system design problems."

    context = {
        'total_completed': completed_interviews.count(),
        'score_history_labels': score_history_labels,
        'score_history_data': score_history_data,
        'section_labels': section_labels,
        'section_scores': section_scores,
        'tech_avg': round(tech_avg, 1),
        'hr_avg': round(hr_avg, 1),
        'skill_breakdown': skill_breakdown,
        'ai_plan': ai_plan,
    }
    return render(request, 'dashboard/performance.html', context)
