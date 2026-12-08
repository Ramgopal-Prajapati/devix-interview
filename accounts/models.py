import os
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.utils import timezone
from django.core.exceptions import ValidationError


def validate_profile_picture(image):
    file_size = image.size
    limit_mb = 3
    if file_size > limit_mb * 1024 * 1024:
        raise ValidationError(f"Maximum profile picture file size is {limit_mb}MB.")
    ext = os.path.splitext(image.name)[1].lower()
    valid_extensions = ['.jpg', '.jpeg', '.png', '.webp']
    if ext not in valid_extensions:
        raise ValidationError("Unsupported file extension. Please upload a JPG, PNG, or WEBP image.")


class CustomUserManager(BaseUserManager):
    def create_user(self, email, full_name, password=None, **extra_fields):
        if not email:
            raise ValueError("The Email field must be set.")
        email = self.normalize_email(email).lower()
        extra_fields.setdefault('is_active', True)
        user = self.model(email=email, full_name=full_name, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email, full_name="Admin", password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(email, full_name, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True, max_length=255, db_index=True)
    full_name = models.CharField(max_length=200)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = CustomUserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-date_joined']

    def __str__(self):
        return f"{self.full_name} ({self.email})"

    def get_full_name(self):
        return self.full_name or self.email

    def get_short_name(self):
        return self.short_name

    @property
    def short_name(self):
        return self.full_name.split()[0] if self.full_name else self.email


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('professional', 'Working Professional'),
    ]

    CATEGORY_CHOICES = [
        ('technical', 'Technical'),
        ('non_technical', 'Non-Technical'),
        ('mixed', 'Mixed'),
    ]

    EDUCATION_CHOICES = [
        ('high_school', 'High School / Secondary'),
        ('diploma', 'Diploma'),
        ('bachelors', 'Bachelor\'s Degree (B.Tech, B.Sc, BCA, B.Com, etc.)'),
        ('masters', 'Master\'s Degree (M.Tech, M.Sc, MCA, MBA, etc.)'),
        ('doctorate', 'Doctorate / PhD'),
        ('other', 'Other'),
    ]

    EXPERIENCE_CHOICES = [
        ('fresher', 'Fresher / Entry Level (0 years)'),
        ('0-1', '0 - 1 Years'),
        ('1-3', '1 - 3 Years'),
        ('3-5', '3 - 5 Years'),
        ('5+', '5+ Years Experienced'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    mobile_number = models.CharField(max_length=20, blank=True)
    address_city = models.CharField(max_length=150, blank=True, verbose_name="Address / City")
    education_level = models.CharField(max_length=30, choices=EDUCATION_CHOICES, default='bachelors')
    college_or_organization = models.CharField(max_length=200, blank=True)
    experience_level = models.CharField(max_length=20, choices=EXPERIENCE_CHOICES, default='fresher')
    interview_category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='technical')
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True, validators=[validate_profile_picture])
    bio = models.TextField(blank=True, max_length=1000)
    target_role = models.CharField(max_length=150, blank=True)
    target_company = models.CharField(max_length=150, blank=True, verbose_name="Target Company / Industry")
    primary_skills = models.CharField(max_length=300, blank=True, verbose_name="Key Skills (e.g. Python, SQL, Django)")
    github_url = models.URLField(max_length=255, blank=True, verbose_name="GitHub Profile")
    linkedin_url = models.URLField(max_length=255, blank=True, verbose_name="LinkedIn Profile")
    portfolio_url = models.URLField(max_length=255, blank=True, verbose_name="Portfolio / Website")
    resume = models.FileField(upload_to='resumes/', blank=True, null=True, verbose_name="Resume (PDF)")
    preferred_voice = models.CharField(max_length=120, default='Indian Female (DeviX Soft)', blank=True, verbose_name="Preferred DeviX Voice")
    voice_pitch = models.FloatField(default=1.15, verbose_name="Voice Pitch")
    voice_speed = models.FloatField(default=0.92, verbose_name="Voice Speed (Rate)")
    gemini_api_key = models.CharField(max_length=255, blank=True, default='', verbose_name="Personal Gemini API Key (Optional)")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile of {self.user.email}"


class UserConsent(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='consents')
    terms_accepted = models.BooleanField(default=True)
    privacy_accepted = models.BooleanField(default=True)
    audio_recording_consent = models.BooleanField(default=False)
    consent_date = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    def __str__(self):
        return f"Consent for {self.user.email} on {self.consent_date.strftime('%Y-%m-%d %H:%M')}"
