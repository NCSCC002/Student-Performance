import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Q

from .models import (
    DEFAULT_ACADEMIC_YEAR,
    DEFAULT_CLASS,
    DEFAULT_COURSE,
    DEFAULT_SEMESTER,
    SUBJECTS,
    Activity,
    Student,
)
from .validators import validate_person_name


# =========================================================
# AUTHENTICATION
# =========================================================

class RegisterForm(UserCreationForm):
    """Sign-up form: creates the Django user AND the Student record."""

    full_name = forms.CharField(
        max_length=100,
        validators=[validate_person_name],
        widget=forms.TextInput(attrs={
            "placeholder": "Enter your full name",
            "autocomplete": "name",
        }),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            "placeholder": "you@example.com",
            "autocomplete": "email",
        }),
    )

    field_order = ["full_name", "username", "email", "password1", "password2"]

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update({
            "placeholder": "Choose a username",
            "autocomplete": "username",
        })
        self.fields["password1"].widget.attrs["placeholder"] = "Create a password"
        self.fields["password2"].widget.attrs["placeholder"] = "Repeat the password"

    def clean_username(self):
        parent_clean = getattr(super(), "clean_username", None)
        username = (
            parent_clean() if parent_clean else self.cleaned_data["username"]
        )
        if len(username) < 4:
            raise forms.ValidationError(
                "Username must contain at least 4 characters."
            )
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "An account with this email already exists."
            )
        return email

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        full_name = self.cleaned_data["full_name"].strip()
        user.email = self.cleaned_data["email"]
        user.first_name = full_name[:150]
        if commit:
            user.save()
            Student.objects.create(
                user=user,
                student_id=Student.generate_student_id(),
                name=full_name,
                course=DEFAULT_COURSE,
                semester=DEFAULT_SEMESTER,
                academic_year=DEFAULT_ACADEMIC_YEAR,
                class_name=DEFAULT_CLASS,
            )
        return user


class LoginForm(AuthenticationForm):
    remember_me = forms.BooleanField(required=False, label="Remember me")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update({
            "placeholder": "Enter your username",
            "autofocus": True,
            "autocomplete": "username",
        })
        self.fields["password"].widget.attrs.update({
            "placeholder": "Enter your password",
            "autocomplete": "current-password",
        })


# =========================================================
# FORMS WITH AN OPTIONAL IMAGE  ("remove photo" checkbox)
# =========================================================

class RemovableImageForm(forms.ModelForm):
    """Base class: lets the user tick 'remove current image'."""

    image_field = "image"          # overridden by subclasses
    remove_image = forms.BooleanField(
        required=False, label="Remove current image"
    )

    def save(self, commit=True):
        instance = super().save(commit=False)
        if (
            self.cleaned_data.get("remove_image")
            and not self.files.get(self.image_field)
        ):
            setattr(instance, self.image_field, "")
        if commit:
            instance.save()
            self.save_m2m()
        return instance


# =========================================================
# STUDENT (staff CRUD)
# =========================================================

_MARK_WIDGETS = {
    field: forms.NumberInput(attrs={"min": 0, "max": 100})
    for field, _ in SUBJECTS
}
_MARK_WIDGETS["attendance"] = forms.NumberInput(attrs={"min": 0, "max": 100})
_MARK_WIDGETS["profile_image"] = forms.FileInput(attrs={
    "accept": "image/png,image/jpeg,image/webp",
    "data-preview": "imagePreview",
})


class StudentForm(RemovableImageForm):

    image_field = "profile_image"

    class Meta:
        model = Student
        fields = [
            "user", "student_id", "name", "course", "semester",
            "academic_year", "class_name",
            *[field for field, _ in SUBJECTS],
            "attendance", "profile_image",
        ]
        widgets = _MARK_WIDGETS
        labels = {
            "user": "Login account",
            "student_id": "Student ID",
            "name": "Full name",
            "class_name": "Class",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Only accounts that do not already own a student record
        # (plus the account of the record being edited).
        self.fields["user"].queryset = (
            User.objects.filter(
                Q(student__isnull=True) | Q(pk=self.instance.user_id)
            )
            .distinct()
            .order_by("username")
        )
        self.fields["user"].empty_label = "— No login account —"

        for field, label in SUBJECTS:
            self.fields[field].label = f"{label} (out of 100)"
        self.fields["attendance"].label = "Attendance (%)"
        self.fields["student_id"].widget.attrs["placeholder"] = "STU2026001"

    def clean_student_id(self):
        student_id = self.cleaned_data["student_id"].strip().upper()
        if not re.fullmatch(r"[A-Z0-9]{5,20}", student_id):
            raise forms.ValidationError(
                "Student ID must be 5-20 letters/digits, e.g. STU2026001."
            )
        return student_id


# =========================================================
# PROFILE (student edits their own details)
# =========================================================

class ProfileForm(RemovableImageForm):

    image_field = "profile_image"

    class Meta:
        model = Student
        fields = ["name", "phone", "date_of_birth", "bio", "profile_image"]
        widgets = {
            "date_of_birth": forms.DateInput(
                attrs={"type": "date"}, format="%Y-%m-%d"
            ),
            "bio": forms.Textarea(attrs={
                "rows": 4,
                "maxlength": 300,
                "placeholder": "A few words about yourself (max 300 characters)",
            }),
            "phone": forms.TextInput(attrs={
                "placeholder": "+919876543210",
                "autocomplete": "tel",
            }),
            "profile_image": forms.FileInput(attrs={
                "accept": "image/png,image/jpeg,image/webp",
                "data-preview": "imagePreview",
            }),
        }
        labels = {
            "name": "Full name",
            "date_of_birth": "Date of birth",
            "profile_image": "Profile picture",
        }

    def clean_phone(self):
        return self.cleaned_data["phone"].replace(" ", "").replace("-", "")


class AccountForm(forms.ModelForm):
    """Lets the user change the e-mail address of their login account."""

    class Meta:
        model = User
        fields = ["email"]
        widgets = {
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        taken = User.objects.filter(email__iexact=email).exclude(
            pk=self.instance.pk
        )
        if taken.exists():
            raise forms.ValidationError(
                "Another account already uses this email."
            )
        return email


# =========================================================
# ACTIVITY (staff CRUD)
# =========================================================

class ActivityForm(RemovableImageForm):

    image_field = "image"

    class Meta:
        model = Activity
        fields = [
            "title", "category", "description",
            "event_date", "location", "image",
        ]
        widgets = {
            "event_date": forms.DateInput(
                attrs={"type": "date"}, format="%Y-%m-%d"
            ),
            "description": forms.Textarea(attrs={"rows": 6}),
            "image": forms.FileInput(attrs={
                "accept": "image/png,image/jpeg,image/webp",
                "data-preview": "imagePreview",
            }),
        }

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if len(title) < 3:
            raise forms.ValidationError("Title must have at least 3 characters.")
        return title

    def clean_description(self):
        description = self.cleaned_data["description"].strip()
        if len(description) < 10:
            raise forms.ValidationError(
                "Description must have at least 10 characters."
            )
        return description
