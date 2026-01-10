from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User


class SignUpForm(UserCreationForm):
    # Add a choice field for the UI, maps to the boolean fields in the model
    USER_TYPES = [
        ("student", "Student"),
        ("teacher", "Teacher"),
    ]
    user_type = forms.ChoiceField(choices=USER_TYPES, widget=forms.RadioSelect)

    class Meta:
        model = User
        fields = (
            "email",
            "username",
            "first_name",
            "last_name",
            "phone_number",
            "birth_date",
            "profile_picture",
        )
        widgets = {
            "birth_date": forms.DateInput(attrs={"type": "date"}),  # HTML5 date picker
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        user_type = self.cleaned_data.get("user_type")
        if user_type == "student":
            user.is_student = True
        elif user_type == "teacher":
            user.is_teacher = True
        if commit:
            user.save()
        return user


class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = [
            "first_name",
            "last_name",
            "email",
            "phone_number",
            "birth_date",
            "profile_picture",
        ]
        widgets = {
            "birth_date": forms.DateInput(
                attrs={"type": "date", "class": "form-control"}
            ),
        }
