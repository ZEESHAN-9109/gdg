from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm

from campus.utils import BootstrapFormMixin
from events.models import Event

from .models import Profile

User = get_user_model()


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    pass


class RegisterForm(BootstrapFormMixin, UserCreationForm):
    first_name = forms.CharField(max_length=50)
    last_name = forms.CharField(max_length=50, required=False)
    email = forms.EmailField()
    department = forms.CharField(max_length=100, required=False)
    year_of_study = forms.IntegerField(min_value=1, max_value=6, required=False)
    interests = forms.MultipleChoiceField(
        choices=Event.Category.choices, required=False, widget=forms.CheckboxSelectMultiple,
        help_text="Used to recommend events.",
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data.get("last_name", "")
        if commit:
            user.save()
            profile = user.profile
            profile.role = Profile.Role.STUDENT  # elevated roles are granted by an administrator
            profile.department = self.cleaned_data.get("department", "")
            profile.year_of_study = self.cleaned_data.get("year_of_study")
            profile.interests = ",".join(self.cleaned_data.get("interests") or [])
            profile.save()
        return user


class UserForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if email and User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("This email is used by another account.")
        return email


class ProfileForm(BootstrapFormMixin, forms.ModelForm):
    interests = forms.MultipleChoiceField(
        choices=Event.Category.choices, required=False, widget=forms.CheckboxSelectMultiple
    )

    class Meta:
        model = Profile
        fields = ("department", "year_of_study", "student_id", "phone", "interests", "bio")
        widgets = {"bio": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial["interests"] = self.instance.interest_list

    def clean_interests(self):
        return ",".join(self.cleaned_data.get("interests") or [])


class StyledPasswordChangeForm(BootstrapFormMixin, PasswordChangeForm):
    pass


class RoleForm(BootstrapFormMixin, forms.Form):
    role = forms.ChoiceField(choices=Profile.Role.choices)
