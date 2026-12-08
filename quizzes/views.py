import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.http import require_POST
from django.db.models import Count, Max

from .models import QuizCategory, Quiz, QuizQuestion, QuizChoice, QuizAttempt


def quiz_list_view(request):
    """
    Main Learning & Quiz Catalog:
    Browse quizzes grouped by category (Python, React, SQL, DSA, System Design, HR),
    filter by difficulty, and view user's past performance badges.
    """
    category_slug = request.GET.get('category', '').strip()
    difficulty = request.GET.get('difficulty', '').strip()
    search = request.GET.get('q', '').strip()

    categories = QuizCategory.objects.filter(is_active=True).prefetch_related('quizzes')
    quizzes = Quiz.objects.filter(is_published=True).select_related('category').prefetch_related('questions')

    if category_slug:
        quizzes = quizzes.filter(category__slug=category_slug)
    if difficulty:
        quizzes = quizzes.filter(difficulty=difficulty)
    if search:
        quizzes = quizzes.filter(title__icontains=search) | quizzes.filter(description__icontains=search)

    # User attempts map: quiz_id -> latest attempt
    user_attempts_map = {}
    if request.user.is_authenticated:
        attempts = QuizAttempt.objects.filter(user=request.user).order_by('completed_at')
        for att in attempts:
            user_attempts_map[att.quiz_id] = att

    # Attach user_attempt directly to quiz instance for easy template rendering
    quizzes_list = list(quizzes)
    for q in quizzes_list:
        q.user_attempt = user_attempts_map.get(q.id)

    context = {
        'categories': categories,
        'quizzes': quizzes_list,
        'selected_category': category_slug,
        'selected_difficulty': difficulty,
        'search_query': search,
    }
    return render(request, 'quizzes/quiz_list.html', context)


@login_required
def quiz_take_view(request, slug):
    """
    Interactive Quiz Taker:
    Renders question runner with countdown timer, progress tracker, code snippets,
    and single-choice options.
    """
    quiz = get_object_or_404(Quiz, slug=slug, is_published=True)
    questions = quiz.questions.all().prefetch_related('choices').order_by('order', 'id')

    # Prepare serialized question payload for client-side runner
    questions_data = []
    for q in questions:
        choices = [
            {'id': c.id, 'text': c.choice_text}
            for c in q.choices.all().order_by('order', 'id')
        ]
        questions_data.append({
            'id': q.id,
            'order': q.order,
            'question_text': q.question_text,
            'code_snippet': q.code_snippet or '',
            'choices': choices,
        })

    context = {
        'quiz': quiz,
        'questions_json': json.dumps(questions_data),
        'total_questions': len(questions_data),
        'time_limit_seconds': quiz.time_limit_minutes * 60,
    }
    return render(request, 'quizzes/quiz_take.html', context)


@login_required
@require_POST
def quiz_submit_api(request, slug):
    """
    Evaluates quiz submission, checks each question against correct choice,
    records QuizAttempt, and returns redirect URL to result scorecard.
    """
    quiz = get_object_or_404(Quiz, slug=slug, is_published=True)

    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({'error': 'Invalid JSON payload'}, status=400)

    # answers_data is a dict: {str(question_id): choice_id}
    answers = data.get('answers', {})
    time_spent_seconds = int(data.get('time_spent_seconds', 0))

    questions = quiz.questions.all().prefetch_related('choices')
    total_questions = questions.count()
    correct_count = 0

    evaluated_answers = {}
    for q in questions:
        user_choice_id = answers.get(str(q.id))
        if user_choice_id is not None:
            try:
                user_choice_id = int(user_choice_id)
            except (ValueError, TypeError):
                user_choice_id = None

        # Find correct choice for this question
        correct_choice = q.choices.filter(is_correct=True).first()
        is_correct = (user_choice_id == correct_choice.id) if (user_choice_id and correct_choice) else False

        if is_correct:
            correct_count += 1

        evaluated_answers[str(q.id)] = {
            'selected_choice_id': user_choice_id,
            'is_correct': is_correct,
            'correct_choice_id': correct_choice.id if correct_choice else None,
        }

    percentage = round((correct_count / total_questions * 100), 1) if total_questions > 0 else 0.0
    is_passed = percentage >= quiz.passing_percentage

    attempt = QuizAttempt.objects.create(
        user=request.user,
        quiz=quiz,
        score=correct_count,
        total_questions=total_questions,
        percentage=percentage,
        is_passed=is_passed,
        time_spent_seconds=time_spent_seconds,
        answers_data=evaluated_answers,
    )

    return JsonResponse({
        'success': True,
        'attempt_id': attempt.id,
        'score': correct_count,
        'total': total_questions,
        'percentage': percentage,
        'is_passed': is_passed,
        'redirect_url': f"/quizzes/result/{attempt.id}/",
    })


@login_required
def quiz_result_view(request, attempt_id):
    """
    Comprehensive Quiz Scorecard & Answer Review:
    Displays score percentage, pass/fail status, detailed question breakdown
    with explanations, selected answers, and next steps for interview prep.
    """
    attempt = get_object_or_404(QuizAttempt, pk=attempt_id, user=request.user)
    quiz = attempt.quiz

    questions = quiz.questions.all().prefetch_related('choices').order_by('order', 'id')
    reviewed_questions = []

    for q in questions:
        ans_info = attempt.answers_data.get(str(q.id), {})
        selected_id = ans_info.get('selected_choice_id')
        is_correct = ans_info.get('is_correct', False)

        choices_list = []
        for c in q.choices.all().order_by('order', 'id'):
            choices_list.append({
                'id': c.id,
                'text': c.choice_text,
                'is_correct': c.is_correct,
                'was_selected': (c.id == selected_id),
            })

        reviewed_questions.append({
            'question': q,
            'is_correct': is_correct,
            'was_answered': selected_id is not None,
            'choices': choices_list,
            'explanation': q.explanation,
        })

    # Format time spent
    mins = attempt.time_spent_seconds // 60
    secs = attempt.time_spent_seconds % 60
    time_spent_formatted = f"{mins}m {secs}s" if mins > 0 else f"{secs}s"

    context = {
        'attempt': attempt,
        'quiz': quiz,
        'reviewed_questions': reviewed_questions,
        'time_spent_formatted': time_spent_formatted,
    }
    return render(request, 'quizzes/quiz_result.html', context)
