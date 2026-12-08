from django import forms
from django.contrib.auth import get_user_model, authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .models import UserProfile, UserConsent

User = get_user_model()


class UserRegistrationForm(forms.ModelForm):
    # User fields
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter your full name', 'autocomplete': 'name'})
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'name@example.com', 'autocomplete': 'email'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Min 12 chars (A-Z, a-z, 0-9, symbol)'})
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm your password'})
    )

    # Profile fields
    role = forms.ChoiceField(
        choices=UserProfile.ROLE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    mobile_number = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91 9876543210'})
    )
    address_city = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Mumbai, Bengaluru, New Delhi'})
    )
    education_level = forms.ChoiceField(
        choices=UserProfile.EDUCATION_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    college_or_organization = forms.CharField(
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'University / College or Current Company'})
    )
    experience_level = forms.ChoiceField(
        choices=UserProfile.EXPERIENCE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    interview_category = forms.ChoiceField(
        choices=UserProfile.CATEGORY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    profile_picture = forms.ImageField(
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control-file', 'accept': 'image/*'})
    )
    terms_consent = forms.BooleanField(
        required=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

    class Meta:
        model = User
        fields = ['full_name', 'email']

    def clean_email(self):
        email = self.cleaned_data.get('email', '').lower().strip()
        if User.objects.filter(email=email).exists():
            raise ValidationError("An account with this email already exists.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password:
            if password != confirm_password:
                self.add_error('confirm_password', "Passwords do not match.")
            else:
                # Apply Django & custom password validators
                try:
                    validate_password(password)
                except ValidationError as e:
                    self.add_error('password', e)

        return cleaned_data

    def save(self, commit=True, request=None):
        user = User.objects.create_user(
            email=self.cleaned_data['email'],
            full_name=self.cleaned_data['full_name'],
            password=self.cleaned_data['password']
        )
        UserProfile.objects.create(
            user=user,
            role=self.cleaned_data.get('role', 'student'),
            mobile_number=self.cleaned_data.get('mobile_number', ''),
            address_city=self.cleaned_data.get('address_city', ''),
            education_level=self.cleaned_data.get('education_level', 'bachelors'),
            college_or_organization=self.cleaned_data.get('college_or_organization', ''),
            experience_level=self.cleaned_data.get('experience_level', 'fresher'),
            interview_category=self.cleaned_data.get('interview_category', 'technical'),
            profile_picture=self.cleaned_data.get('profile_picture')
        )
        ip = None
        if request:
            ip = request.META.get('HTTP_X_FORWARDED_FOR', request.META.get('REMOTE_ADDR'))
        UserConsent.objects.create(
            user=user,
            terms_accepted=True,
            privacy_accepted=True,
            ip_address=ip
        )
        return user


class UserLoginForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'name@example.com', 'autocomplete': 'username'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter your password', 'autocomplete': 'current-password'})
    )

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get('email', '').lower().strip()
        password = cleaned_data.get('password')

        if email and password:
            user = authenticate(email=email, password=password)
            if not user:
                raise ValidationError("Invalid email or password.")
            if not user.is_active:
                raise ValidationError("Your account is currently disabled. Please contact support.")
            cleaned_data['user'] = user
        return cleaned_data


class UserProfileEditForm(forms.ModelForm):
    full_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control'}))

    class Meta:
        model = UserProfile
        fields = [
            'role', 'mobile_number', 'address_city', 'education_level',
            'college_or_organization', 'experience_level', 'interview_category',
            'target_role', 'target_company', 'primary_skills', 'bio', 'profile_picture',
            'resume', 'github_url', 'linkedin_url', 'portfolio_url',
            'preferred_voice', 'voice_pitch', 'voice_speed', 'gemini_api_key'
        ]
        widgets = {
            'role': forms.Select(attrs={'class': 'form-control'}),
            'mobile_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91 9876543210'}),
            'address_city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Bengaluru, Mumbai'}),
            'education_level': forms.Select(attrs={'class': 'form-control'}),
            'college_or_organization': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'College or Company name'}),
            'experience_level': forms.Select(attrs={'class': 'form-control'}),
            'interview_category': forms.Select(attrs={'class': 'form-control'}),
            'target_role': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Python Backend Developer'}),
            'target_company': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Google, Microsoft, TCS, Startup'}),
            'primary_skills': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Python, Django, PostgreSQL, Docker, Git'}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Brief summary of your career background and interests...'}),
            'profile_picture': forms.FileInput(attrs={'class': 'form-control-file', 'accept': 'image/*'}),
            'resume': forms.FileInput(attrs={'class': 'form-control-file', 'accept': '.pdf,.doc,.docx'}),
            'github_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://github.com/yourusername'}),
            'linkedin_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://linkedin.com/in/yourprofile'}),
            'portfolio_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://yourportfolio.com'}),
            'preferred_voice': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Microsoft Heera (Indian English Female)'}),
            'voice_pitch': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.05', 'min': '0.5', 'max': '2.0'}),
            'voice_speed': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.05', 'min': '0.5', 'max': '1.5'}),
            'gemini_api_key': forms.PasswordInput(render_value=True, attrs={'class': 'form-control', 'placeholder': 'AIza... (Optional free key from Google AI Studio)'}),
        }


class PasswordChangeCustomForm(forms.Form):
    old_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Current password'})
    )
    new_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'New password (min 12 chars)'})
    )
    confirm_new_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm new password'})
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_old_password(self):
        old_password = self.cleaned_data.get('old_password')
        if not self.user.check_password(old_password):
            raise ValidationError("Incorrect current password.")
        return old_password

    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get('new_password')
        confirm_new_password = cleaned_data.get('confirm_new_password')

        if new_password and confirm_new_password:
            if new_password != confirm_new_password:
                self.add_error('confirm_new_password', "New passwords do not match.")
            else:
                try:
                    validate_password(new_password, self.user)
                except ValidationError as e:
                    self.add_error('new_password', e)
        return cleaned_data
