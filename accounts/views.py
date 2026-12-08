from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from notifications.models import Notification
from .forms import (
    UserRegistrationForm,
    UserLoginForm,
    UserProfileEditForm,
    PasswordChangeCustomForm
)
from .models import UserProfile


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save(request=request)
            # Create welcoming notification
            Notification.objects.create(
                user=user,
                title="Welcome to DeviX!",
                message="Welcome aboard! Get started by setting up your first AI interview practice session.",
                notification_type="system",
                link="/interview/setup/"
            )
            login(request, user, backend='accounts.backends.CaseInsensitiveEmailBackend')
            messages.success(request, f"Welcome to DeviX, {user.full_name}! Your account is now active.")
            return redirect('dashboard')
    else:
        form = UserRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    from django.core.cache import cache
    from django.utils.http import url_has_allowed_host_and_scheme

    if request.user.is_authenticated:
        return redirect('dashboard')

    raw_next = request.POST.get('next') or request.GET.get('next', '')
    if raw_next and url_has_allowed_host_and_scheme(
        raw_next,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = raw_next
    else:
        next_url = 'dashboard'

    if request.method == 'POST':
        client_ip = (request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')[0].strip() or request.META.get('REMOTE_ADDR', 'unknown'))
        email_input = request.POST.get('email', '').strip().lower()
        ip_key = f"login_fail_ip:{client_ip}"
        acct_key = f"login_fail_acct:{email_input}" if email_input else ""
        if cache.get(ip_key, 0) >= 10 or (acct_key and cache.get(acct_key, 0) >= 10):
            messages.error(request, "Too many failed login attempts. Please wait 10 minutes before trying again.")
            form = UserLoginForm()
            return render(request, 'accounts/login.html', {'form': form, 'next': next_url}, status=429)

        form = UserLoginForm(request.POST)
        if form.is_valid():
            cache.delete(ip_key)
            if acct_key:
                cache.delete(acct_key)
            user = form.cleaned_data['user']
            login(request, user)
            messages.success(request, f"Welcome back, {user.short_name}!")
            return redirect(next_url)
        else:
            cache.set(ip_key, cache.get(ip_key, 0) + 1, 600)
            if acct_key:
                cache.set(acct_key, cache.get(acct_key, 0) + 1, 600)
    else:
        form = UserLoginForm()

    return render(request, 'accounts/login.html', {'form': form, 'next': next_url})


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out successfully.")
    return redirect('home')


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    interviews = request.user.interviews.all()
    completed_interviews = interviews.filter(status='completed')

    context = {
        'profile': profile,
        'total_interviews': interviews.count(),
        'completed_interviews': completed_interviews.count(),
        'recent_interviews': completed_interviews[:5],
    }
    return render(request, 'accounts/profile.html', context)


@login_required
def edit_profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        form = UserProfileEditForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            request.user.full_name = form.cleaned_data['full_name']
            request.user.save()
            form.save()
            messages.success(request, "Your profile details have been updated successfully.")
            return redirect('profile')
    else:
        initial = {'full_name': request.user.full_name}
        form = UserProfileEditForm(instance=profile, initial=initial)

    return render(request, 'accounts/edit_profile.html', {'form': form, 'profile': profile})


@login_required
def change_password_view(request):
    if request.method == 'POST':
        form = PasswordChangeCustomForm(request.user, request.POST)
        if form.is_valid():
            new_password = form.cleaned_data['new_password']
            request.user.set_password(new_password)
            request.user.save()
            update_session_auth_hash(request, request.user)
            messages.success(request, "Your password has been changed successfully.")
            return redirect('profile')
    else:
        form = PasswordChangeCustomForm(request.user)

    return render(request, 'accounts/change_password.html', {'form': form})


def forgot_password_view(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        messages.info(request, f"If an active account exists for {email}, a secure password reset link has been dispatched.")
        return redirect('login')
    return render(request, 'accounts/forgot_password.html')
