from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import UserProfile


class RegisterForm(UserCreationForm):
    email      = forms.EmailField(required=True, help_text='Required. Used for daily diet notifications.')
    first_name = forms.CharField(max_length=50, required=True)
    last_name  = forms.CharField(max_length=50, required=True)

    class Meta:
        model  = User
        fields = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email      = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name  = self.cleaned_data['last_name']
        if commit:
            user.save()
        return user


class UserProfileForm(forms.ModelForm):
    class Meta:
        model   = UserProfile
        exclude = ['user', 'created_at', 'updated_at']
        widgets = {
            'foods_to_avoid':   forms.TextInput(attrs={'placeholder': 'e.g. broccoli, mushrooms'}),
            'foods_to_include': forms.TextInput(attrs={'placeholder': 'e.g. paneer, oats, chicken'}),
        }
        labels = {
            'height_cm':         'Height (cm)',
            'current_weight_kg': 'Current Weight (kg)',
            'target_weight_kg':  'Target Weight (kg)',
            'duration_weeks':    'Duration to Achieve Goal (weeks)',
            'notify_email':      'Send daily diet plan via Email at 8 AM',
        }
