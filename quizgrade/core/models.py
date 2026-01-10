from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError
from datetime import date
import string
import random


# Custom Validator for Date of Birth
def validate_dob(value):
    if value > date.today():
        raise ValidationError("Date of birth cannot be in the future.")


# Function to generate unique 9-character alphanumeric code
def generate_quiz_code():
    """Generate a unique 9-character alphanumeric lowercase code"""
    chars = string.ascii_lowercase + string.digits
    while True:
        code = "".join(random.choices(chars, k=9))
        if not Quiz.objects.filter(code=code).exists():
            return code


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


class Quiz(models.Model):
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name="quizzes")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    code = models.CharField(
        max_length=9,
        unique=True,
        blank=True,
        help_text="Unique code for students to link the quiz",
    )
    is_published = models.BooleanField(
        default=False, help_text="If unchecked, students cannot take this quiz"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        # Generate code if not provided
        if not self.code:
            self.code = generate_quiz_code()
        super().save(*args, **kwargs)


class Question(models.Model):
    QUESTION_TYPES = [
        ("single", "Single correct answer"),
        ("multiple", "Multiple correct answers"),
        ("text", "Text answer"),
    ]

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="questions")
    text = models.CharField(max_length=500)
    question_type = models.CharField(
        max_length=10, choices=QUESTION_TYPES, default="single"
    )
    tags = models.CharField(
        max_length=500, blank=True, help_text="Comma-separated tags for text analysis"
    )

    def __str__(self):
        return self.text


class Choice(models.Model):
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE, related_name="choices"
    )
    text = models.CharField(max_length=200)
    is_correct = models.BooleanField(default=False)


class QuizResult(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="results")
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="results")
    score = models.FloatField()
    reviewed_score = models.FloatField(
        null=True, blank=True, help_text="Optional teacher override"
    )
    feedback = models.TextField(blank=True)
    passed = models.BooleanField(
        null=True, blank=True, help_text="Whether the student passed the quiz"
    )
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.username} - {self.quiz.title}: {self.score}%"

    @property
    def display_score(self):
        return self.reviewed_score if self.reviewed_score is not None else self.score

    @property
    def grade(self):
        """Return grade on 1-10 scale rounded to 2 decimals based on display_score."""
        return round((self.display_score or 0) / 10, 2)


class StudentAnswer(models.Model):
    """Store individual student answers for each question"""

    quiz_result = models.ForeignKey(
        QuizResult, on_delete=models.CASCADE, related_name="answers"
    )
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    answer_text = models.TextField(
        blank=True, help_text="For text questions, stores the student's written answer"
    )
    selected_choice = models.ForeignKey(
        Choice,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text="For multiple choice questions",
    )
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.quiz_result.student.username} - Q{self.question.id}: {'✓' if self.is_correct else '✗'}"


class StudentEnrollment(models.Model):
    """Track which students are enrolled in which quizzes"""

    student = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="enrollments"
    )
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="enrollments")
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("student", "quiz")

    def __str__(self):
        return f"{self.student.username} enrolled in {self.quiz.title}"
