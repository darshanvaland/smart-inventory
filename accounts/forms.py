from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password

from accounts.models import User


class StyledAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'field-input')
        self.fields['username'].widget.attrs['placeholder'] = 'Username'
        self.fields['password'].widget.attrs['placeholder'] = 'Password'


class RegisterForm(forms.ModelForm):
    password1 = forms.CharField(label='Password', widget=forms.PasswordInput(attrs={'class': 'field-input', 'placeholder': 'Create a password'}))
    password2 = forms.CharField(label='Confirm password', widget=forms.PasswordInput(attrs={'class': 'field-input', 'placeholder': 'Re-enter your password'}))

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'username', 'email', 'phone')
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'field-input', 'placeholder': 'First name'}),
            'last_name': forms.TextInput(attrs={'class': 'field-input', 'placeholder': 'Last name'}),
            'username': forms.TextInput(attrs={'class': 'field-input', 'placeholder': 'Choose a username'}),
            'email': forms.EmailInput(attrs={'class': 'field-input', 'placeholder': 'you@example.com'}),
            'phone': forms.TextInput(attrs={'class': 'field-input', 'placeholder': 'Phone number'}),
        }

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_password2(self):
        p1 = self.cleaned_data.get('password1')
        p2 = self.cleaned_data.get('password2')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError('Passwords do not match.')
        validate_password(p2)
        return p2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user
