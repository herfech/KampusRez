from django import forms
from django.conf import settings
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import User


def is_institutional_email(email):
    """
    TR: E-posta, izin verilen kurumsal alan adlarından birine mi ait? (alt alan adları da kabul edilir)
    ES: ¿El correo pertenece a uno de los dominios institucionales permitidos? (se aceptan subdominios)
    """

    if not settings.ALLOWED_EMAIL_DOMAINS:
        return True
    domain = email.rsplit("@", 1)[-1].lower()
    return any(domain == d or domain.endswith("." + d) for d in settings.ALLOWED_EMAIL_DOMAINS)


class RegisterForm(UserCreationForm):

    email = forms.EmailField(label="Kurumsal e-posta")
    first_name = forms.CharField(label="Ad", max_length=150)
    last_name = forms.CharField(label="Soyad", max_length=150)
    school_number = forms.CharField(label="Öğrenci / Personel No", max_length=20)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "school_number")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if not is_institutional_email(email):
            domains = ", ".join("@" + d for d in settings.ALLOWED_EMAIL_DOMAINS)
            raise forms.ValidationError(f"Lütfen kurumsal e-posta adresinizi kullanın ({domains}).")

        if User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError("Bu e-posta adresiyle zaten bir hesap var.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data["email"]
        user.email = self.cleaned_data["email"]
        user.role = User.Role.STUDENT
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    username = forms.CharField(label="E-posta", widget=forms.TextInput(attrs={"autofocus": True}))

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        return username.lower() if "@" in username else username


class ProfileForm(forms.ModelForm):

    class Meta:
        model = User
        fields = ("first_name", "last_name", "school_number")
        labels = {"first_name": "Ad", "last_name": "Soyad"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True
