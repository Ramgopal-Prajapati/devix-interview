import uuid
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.utils import timezone
from .models import Course, Lesson, CourseEnrollment, LessonProgress
from payments.models import PaymentTransaction
from notifications.models import Notification


def course_list_view(request):
    """
    Public Course Catalog with search and category filters.
    """
    courses = Course.objects.filter(is_published=True)

    q = request.GET.get('q', '').strip()
    category = request.GET.get('category')
    pricing = request.GET.get('type')

    if q:
        courses = courses.filter(
            Q(title__icontains=q) | Q(description__icontains=q) | Q(instructor__icontains=q)
        )
    if category:
        courses = courses.filter(category=category)
    if pricing == 'free':
        courses = courses.filter(is_free=True)
    elif pricing == 'paid':
        courses = courses.filter(is_free=False)

    context = {
        'courses': courses,
        'search_query': q,
        'selected_category': category,
        'selected_type': pricing,
    }
    return render(request, 'courses/course_list.html', context)


def course_detail_view(request, slug):
    """
    Course Details & Syllabus Page.
    """
    course = get_object_or_404(Course, slug=slug, is_published=True)
    lessons = course.lessons.all().order_by('order')

    enrollment = None
    if request.user.is_authenticated:
        enrollment = CourseEnrollment.objects.filter(user=request.user, course=course).first()

    context = {
        'course': course,
        'lessons': lessons,
        'enrollment': enrollment,
    }
    return render(request, 'courses/course_detail.html', context)


@login_required
def enroll_course_view(request, slug):
    """
    Enroll candidate in course.
    Free courses enroll immediately with status='assigned'.
    Paid courses redirect to purchase request checkout.
    """
    course = get_object_or_404(Course, slug=slug, is_published=True)
    enrollment = CourseEnrollment.objects.filter(user=request.user, course=course).first()

    if course.is_free:
        if not enrollment:
            enrollment = CourseEnrollment.objects.create(
                user=request.user,
                course=course,
                status='assigned',
                is_paid=True
            )
        else:
            enrollment.status = 'assigned'
            enrollment.is_paid = True
            enrollment.save()

        # Initialize progress records for all lessons
        for lesson in course.lessons.all():
            LessonProgress.objects.get_or_create(enrollment=enrollment, lesson=lesson)

        messages.success(request, f"You are now enrolled in free course '{course.title}'!")
        first_lesson = course.lessons.first()
        if first_lesson:
            return redirect('lesson_view', slug=course.slug, order=first_lesson.order)
        return redirect('my_learning')
    else:
        if enrollment and enrollment.status == 'assigned':
            first_lesson = course.lessons.first()
            if first_lesson:
                return redirect('lesson_view', slug=course.slug, order=first_lesson.order)
            return redirect('my_learning')
        # Redirect to purchase request checkout
        return redirect('course_checkout', slug=course.slug)


@login_required
def course_checkout_view(request, slug):
    """
    Course purchase request workflow:
    Candidate submits purchase request with details and optional note.
    Request is saved with status='pending' and notification sent to Admin to assign/reject.
    """
    course = get_object_or_404(Course, slug=slug, is_published=True)
    if course.is_free:
        return redirect('enroll_course', slug=course.slug)

    existing_enrollment = CourseEnrollment.objects.filter(user=request.user, course=course).first()
    if existing_enrollment and existing_enrollment.status == 'assigned':
        messages.info(request, f"You already have active access to '{course.title}'.")
        return redirect('course_detail', slug=course.slug)

    if request.method == 'POST':
        notes = request.POST.get('request_notes', '').strip()
        txn_id = f"REQ-{uuid.uuid4().hex[:8].upper()}"

        PaymentTransaction.objects.create(
            user=request.user,
            course=course,
            transaction_id=txn_id,
            amount=course.price,
            currency="USD",
            status="pending",
            payment_gateway="ADMIN_REQUEST",
            raw_response_json={"notes": notes, "requested_by": request.user.email}
        )

        enrollment, created = CourseEnrollment.objects.get_or_create(
            user=request.user,
            course=course,
            defaults={
                'status': 'pending',
                'is_paid': False,
                'request_notes': notes,
            }
        )
        if not created:
            enrollment.status = 'pending'
            enrollment.is_paid = False
            enrollment.request_notes = notes
            enrollment.enrolled_at = timezone.now()
            enrollment.save()

        # Notification for the Candidate
        Notification.objects.create(
            user=request.user,
            title="Purchase Request Submitted",
            message=f"Your purchase request for '{course.title}' has been submitted. The admin team will review and assign access shortly.",
            notification_type="course",
            link=f"/courses/{course.slug}/"
        )

        # Notification for all staff/superusers (Admin)
        from django.contrib.auth import get_user_model
        UserModel = get_user_model()
        admins = UserModel.objects.filter(is_staff=True) | UserModel.objects.filter(is_superuser=True)
        for adm in admins.distinct():
            Notification.objects.create(
                user=adm,
                title="New Course Purchase Request",
                message=f"Candidate {request.user.full_name} ({request.user.email}) requested access to '{course.title}' (${course.price}).",
                notification_type="system",
                link="/mainadmin/course-requests/"
            )

        messages.success(request, f"Your purchase request for '{course.title}' has been sent to the administrator. Access will be unlocked once assigned!")
        return redirect('course_detail', slug=course.slug)

    context = {
        'course': course,
        'existing_enrollment': existing_enrollment,
    }
    return render(request, 'courses/checkout.html', context)


@login_required
def lesson_view(request, slug, order):
    """
    Lesson content page with video/reading and 'Mark as Completed' progression.
    Requires status='assigned' for paid courses.
    """
    course = get_object_or_404(Course, slug=slug, is_published=True)
    lesson = get_object_or_404(Lesson, course=course, order=order)

    # Permission check for paid courses
    if not course.is_free and not lesson.is_preview:
        enrollment = CourseEnrollment.objects.filter(user=request.user, course=course, status='assigned').first()
        if not enrollment:
            pending_req = CourseEnrollment.objects.filter(user=request.user, course=course, status='pending').first()
            if pending_req:
                messages.warning(request, "Your purchase request for this course is pending admin assignment. Access will unlock once approved.")
            else:
                messages.warning(request, "Please request or purchase this course to access full lessons.")
            return redirect('course_detail', slug=course.slug)
    else:
        enrollment, _ = CourseEnrollment.objects.get_or_create(
            user=request.user, course=course, defaults={'status': 'assigned', 'is_paid': course.is_free}
        )

    progress, _ = LessonProgress.objects.get_or_create(enrollment=enrollment, lesson=lesson)

    if request.method == 'POST' and 'mark_complete' in request.POST:
        progress.is_completed = True
        progress.completed_at = timezone.now()
        progress.save()
        enrollment.update_progress()
        messages.success(request, f"Lesson {lesson.order} marked as completed!")

        # Advance to next lesson if available
        next_lesson = course.lessons.filter(order__gt=lesson.order).order_by('order').first()
        if next_lesson:
            return redirect('lesson_view', slug=course.slug, order=next_lesson.order)

    all_lessons = course.lessons.all().order_by('order')
    completed_lesson_ids = set(enrollment.lesson_progresses.filter(is_completed=True).values_list('lesson_id', flat=True))

    next_lesson = course.lessons.filter(order__gt=lesson.order).order_by('order').first()
    prev_lesson = course.lessons.filter(order__lt=lesson.order).order_by('-order').first()

    context = {
        'course': course,
        'lesson': lesson,
        'progress': progress,
        'enrollment': enrollment,
        'all_lessons': all_lessons,
        'completed_lesson_ids': completed_lesson_ids,
        'next_lesson': next_lesson,
        'prev_lesson': prev_lesson,
    }
    return render(request, 'courses/lesson.html', context)


@login_required
def my_learning_view(request):
    """
    Student's Enrolled Courses and Learning Progress.
    Distinguishes between active assigned courses and pending purchase requests.
    """
    all_enrollments = CourseEnrollment.objects.filter(user=request.user).select_related('course').order_by('-enrolled_at')
    assigned_enrollments = all_enrollments.filter(status='assigned')
    pending_enrollments = all_enrollments.filter(status='pending')
    rejected_enrollments = all_enrollments.filter(status='rejected')

    context = {
        'enrollments': assigned_enrollments,
        'assigned_enrollments': assigned_enrollments,
        'pending_enrollments': pending_enrollments,
        'rejected_enrollments': rejected_enrollments,
        'all_enrollments': all_enrollments,
    }
    return render(request, 'courses/my_learning.html', context)
