from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from .forms import SignUpForm
from .models import Quiz, Question, Choice, QuizResult


def index(request):
    """Landing page (public)."""
    if request.user.is_authenticated:
        return redirect("home")
    return render(request, "core/index.html")


def register(request):
    """Handles User Registration."""
    if request.method == "POST":
        form = SignUpForm(
            request.POST, request.FILES
        )  # request.FILES is needed for images
        if form.is_valid():
            user = form.save()
            login(request, user)  # Auto-login after register
            return redirect("home")
    else:
        form = SignUpForm()
    return render(request, "core/register.html", {"form": form})


@login_required
def home(request):
    """Protected Home Page - Logic checks based on role."""
    context = {
        "is_teacher": request.user.is_teacher,
    }

    if request.user.is_teacher:
        # Teachers see their own quizzes
        context["quizzes"] = Quiz.objects.filter(teacher=request.user)
    else:
        # Students see all available quizzes
        # Ideally, you'd filter this by class/group, but for now show all
        context["quizzes"] = Quiz.objects.all()
        # Also fetch their past results
        context["results"] = QuizResult.objects.filter(student=request.user)

    return render(request, "core/home.html", context)


@login_required
def create_quiz(request):
    # Check if the user is a teacher. If it's a student, redirect to home.
    if not request.user.is_teacher:
        return redirect("home")

    if request.method == "POST":
        title = request.POST.get("title")

        # 1. Create the parent Quiz
        quiz = Quiz.objects.create(teacher=request.user, title=title)

        # 2. Iterate through POST data to find questions
        # Logic: We look for keys starting with "question_" (e.g., question_1, question_2)
        for key in request.POST:
            if key.startswith("question_"):
                # Extract the question ID (e.g., from "question_1" we take "1")
                q_id = key.split("_")[1]

                question_text = request.POST.get(key)

                # Save the Question
                question = Question.objects.create(quiz=quiz, text=question_text)

                # 3. Save the Answer Choices for this question
                choice1_text = request.POST.get(f"q{q_id}_choice1")
                choice2_text = request.POST.get(f"q{q_id}_choice2")
                correct_choice = request.POST.get(
                    f"correct_{q_id}"
                )  # Will be "1" or "2"

                # Save Choice 1
                Choice.objects.create(
                    question=question,
                    text=choice1_text,
                    is_correct=(correct_choice == "1"),
                )

                # Save Choice 2
                Choice.objects.create(
                    question=question,
                    text=choice2_text,
                    is_correct=(correct_choice == "2"),
                )

        return redirect("home")

    return render(request, "core/create_quiz.html")


@login_required
def take_quiz(request, quiz_id):
    # Fetch the quiz object or return 404
    try:
        quiz = Quiz.objects.get(id=quiz_id)
    except Quiz.DoesNotExist:
        return redirect("home")

    if request.method == "POST":
        score = 0
        total_questions = quiz.questions.count()

        # Calculate score
        for question in quiz.questions.all():
            # Get the selected choice ID from the form
            selected_choice_id = request.POST.get(str(question.id))

            if selected_choice_id:
                selected_choice = Choice.objects.get(id=selected_choice_id)
                if selected_choice.is_correct:
                    score += 1

        # Calculate percentage
        final_score = (score / total_questions) * 100 if total_questions > 0 else 0

        # Save the result
        QuizResult.objects.create(student=request.user, quiz=quiz, score=final_score)

        return redirect("home")

    return render(request, "core/take_quiz.html", {"quiz": quiz})
