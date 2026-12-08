from django import forms
from question_bank.models import JobRole, Skill
from .models import InterviewConfiguration


class InterviewConfigurationForm(forms.ModelForm):
    skills = forms.ModelMultipleChoiceField(
        queryset=Skill.objects.filter(is_active=True),
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'skill-checkbox'}),
        required=True
    )

    class Meta:
        model = InterviewConfiguration
        fields = [
            'category', 'job_role', 'skills', 'experience_level',
            'difficulty', 'language', 'duration_minutes',
            'project_details', 'target_company', 'resume_file'
        ]
        widgets = {
            'category': forms.Select(attrs={'class': 'form-control', 'id': 'categorySelect'}),
            'job_role': forms.Select(attrs={'class': 'form-control', 'id': 'jobRoleSelect'}),
            'experience_level': forms.Select(choices=[
                ('fresher', 'Fresher / Entry Level'),
                ('0-1', '0 - 1 Years'),
                ('1-3', '1 - 3 Years'),
                ('3-5', '3 - 5 Years'),
                ('5+', '5+ Years Senior'),
            ], attrs={'class': 'form-control'}),
            'difficulty': forms.Select(attrs={'class': 'form-control'}),
            'language': forms.Select(attrs={'class': 'form-control'}),
            'duration_minutes': forms.Select(choices=[
                (15, '15 Minutes (Express Mock)'),
                (30, '30 Minutes (Standard Comprehensive)'),
                (45, '45 Minutes (In-depth Technical)'),
                (60, '60 Minutes (Full Panel Simulation)'),
            ], attrs={'class': 'form-control'}),
            'project_details': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Summarize your key project(s): What problem did it solve? What was your architecture, stack, and individual contribution?'
            }),
            'target_company': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. Google, Amazon, TCS, Deloitte, Fintech Startup'
            }),
            'resume_file': forms.FileInput(attrs={'class': 'form-control-file'}),
        }
