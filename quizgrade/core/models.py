from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError
from datetime import date


# Custom Validator for Date of Birth
def validate_dob(value):
    if value > date.today():
        raise ValidationError("Date of birth cannot be in the future.")


class User(AbstractUser):
    # Logic for roles
    is_student = models.BooleanField(default=False)
    is_teacher = models.BooleanField(default=False)

    # Validators
    phone_regex = RegexValidator(
        regex=r"^\d{10}$",
        message="Phone number must be entered in the format: '0712345678'. Up to 10 digits allowed.",
    )

    # Custom Fields
    email = models.EmailField(unique=True)  # Make email mandatory and unique
    phone_number = models.CharField(validators=[phone_regex], max_length=10, blank=True)
    birth_date = models.DateField(null=True, blank=True, validators=[validate_dob])
    profile_picture = models.ImageField(
        upload_to="profile_pics/", null=True, blank=True
    )

    # Use email as the primary login identifier instead of username
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username", "first_name", "last_name"]

    def __str__(self):
        return f"{self.username} ({'Teacher' if self.is_teacher else 'Student'})"
