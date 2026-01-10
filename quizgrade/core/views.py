import json
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required
from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import OuterRef, Subquery
from .forms import SignUpForm, UserUpdateForm
from .models import Quiz, Question, Choice, QuizResult, StudentAnswer, StudentEnrollment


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


def login_expired_redirect(request):
    """Redirect to login with expired flag when @login_required triggers."""
    next_url = request.GET.get("next", "/")
    return redirect(f"{reverse('login')}?expired=1&next={next_url}")


class CustomLoginView(LoginView):
    """Custom login view to show session expired message."""

    template_name = "core/login.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Check if user was redirected due to session expiration
        if self.request.GET.get("expired") == "1":
            context["session_expired"] = True
        return context


custom_login = CustomLoginView.as_view()


@login_required
def profile(request):
    """View and update user profile."""
    if request.method == "POST":
        form = UserUpdateForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect("profile")
    else:
        form = UserUpdateForm(instance=request.user)

    return render(request, "core/profile.html", {"form": form})


@login_required
def delete_account(request):
    """Allow a logged-in user to delete their account after password confirmation."""

    quiz_count = Quiz.objects.filter(teacher=request.user).count()
    enrollment_count = StudentEnrollment.objects.filter(student=request.user).count()
    result_count = QuizResult.objects.filter(student=request.user).count()

    if request.method == "POST":
        password = request.POST.get("password", "")

        if not password:
            messages.error(request, "Enter your password to confirm account deletion.")
        elif not request.user.check_password(password):
            messages.error(request, "Incorrect password. Account was not deleted.")
        else:
            user = request.user
            logout(request)
            user.delete()
            messages.success(
                request,
                "Your account and any quizzes you created have been deleted.",
            )
            return redirect("index")

    return render(
        request,
        "core/delete_account.html",
        {
            "quiz_count": quiz_count,
            "enrollment_count": enrollment_count,
            "result_count": result_count,
        },
    )


@login_required
def home(request):
    """Protected Home Page - Logic checks based on role."""
    context = {
        "is_teacher": request.user.is_teacher,
    }

    if request.user.is_teacher:
        # Teachers see their own quizzes (all, including unpublished)
        context["quizzes"] = Quiz.objects.filter(teacher=request.user)
        context["pending_count"] = QuizResult.objects.filter(
            quiz__teacher=request.user, reviewed_score__isnull=True
        ).count()
    else:
        # Students see only linked quizzes that are not yet completed
        student_result_subquery = QuizResult.objects.filter(
            student=request.user, quiz=OuterRef("pk")
        ).values("id")[:1]

        context["quizzes"] = (
            Quiz.objects.filter(enrollments__student=request.user)
            .annotate(student_result_id=Subquery(student_result_subquery))
            .filter(student_result_id__isnull=True)
            .distinct()
        )
        # Past results and taken ids for history display
        context["results"] = QuizResult.objects.filter(student=request.user)
        context["taken_quiz_ids"] = list(
            QuizResult.objects.filter(student=request.user).values_list(
                "quiz_id", flat=True
            )
        )

    return render(request, "core/home.html", context)


@login_required
def quizzes(request):
    """List all available quizzes."""
    context = {"is_teacher": request.user.is_teacher}

    if request.user.is_teacher:
        context["quizzes"] = Quiz.objects.filter(teacher=request.user)
        context["pending_count"] = QuizResult.objects.filter(
            quiz__teacher=request.user, reviewed_score__isnull=True
        ).count()
    else:
        student_result_subquery = QuizResult.objects.filter(
            student=request.user, quiz=OuterRef("pk")
        ).values("id")[:1]

        context["quizzes"] = (
            Quiz.objects.filter(enrollments__student=request.user)
            .annotate(student_result_id=Subquery(student_result_subquery))
            .filter(student_result_id__isnull=True)
            .distinct()
        )
        context["taken_quiz_ids"] = list(
            QuizResult.objects.filter(student=request.user).values_list(
                "quiz_id", flat=True
            )
        )

    return render(request, "core/quizzes.html", context)


@login_required
def grades(request):
    """Show grades history for students and all graded submissions for teachers."""
    context = {"is_teacher": request.user.is_teacher}

    if request.user.is_teacher:
        context["results"] = (
            QuizResult.objects.filter(quiz__teacher=request.user)
            .select_related("quiz", "student")
            .order_by("-submitted_at")
        )
    else:
        context["results"] = (
            QuizResult.objects.filter(student=request.user)
            .select_related("quiz")
            .order_by("-submitted_at")
        )

    return render(request, "core/grades.html", context)


@login_required
def create_quiz(request):
    if not request.user.is_teacher:
        return redirect("home")

    return handle_quiz_save(request)


@login_required
def edit_quiz(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    if request.user != quiz.teacher:
        return redirect("home")

    # Prevent edits after any student has taken the quiz
    if QuizResult.objects.filter(quiz=quiz).exists():
        messages.error(
            request,
            "This quiz already has submissions and can no longer be edited.",
        )
        return redirect("quiz_detail", quiz_id=quiz.id)

    return handle_quiz_save(request, quiz)


def handle_quiz_save(request, quiz=None):
    """
    Shared logic for Creating and Editing quizzes to avoid duplicate code.
    If 'quiz' is provided, we are in EDIT mode.
    If 'quiz' is None, we are in CREATE mode.
    """
    template_name = "core/edit_quiz.html" if quiz else "core/create_quiz.html"

    def render_form(quiz_data):
        context = {
            "page_title": "Edit quiz" if quiz else "Create new quiz",
            "quiz_json": json.dumps(quiz_data, cls=DjangoJSONEncoder)
            if quiz_data
            else "null",
        }
        if quiz:
            context["quiz"] = quiz
        return render(request, template_name, context)

    def serialize_quiz(obj):
        if not obj:
            return None
        payload = {"title": obj.title, "questions": []}
        for q in obj.questions.all():
            payload["questions"].append(
                {
                    "id": q.id,
                    "text": q.text,
                    "type": q.question_type,
                    "tags": q.tags,
                    "choices": [
                        {"id": c.id, "text": c.text, "is_correct": c.is_correct}
                        for c in q.choices.all()
                    ],
                }
            )
        return payload

    if request.method == "POST":
        title = (request.POST.get("title") or "").strip()

        # Parse questions from POST first (no DB writes yet)
        questions_data = []
        for key in request.POST:
            if key.startswith("question_text_"):
                dom_id = key.split("_")[-1]
                q_text = (request.POST.get(f"question_text_{dom_id}") or "").strip()
                q_type = request.POST.get(f"question_type_{dom_id}", "single")
                q_tags = (request.POST.get(f"tags_{dom_id}", "") or "").strip()
                db_id = request.POST.get(f"question_db_id_{dom_id}")

                correct_indices = set(request.POST.getlist(f"correct_{dom_id}"))
                choices = []
                for choice_key in request.POST:
                    if choice_key.startswith(f"choice_{dom_id}_"):
                        c_index = choice_key.split("_")[-1]
                        c_text = (request.POST.get(choice_key) or "").strip()
                        if not c_text:
                            continue
                        choices.append(
                            {
                                "index": c_index,
                                "text": c_text,
                                "db_id": request.POST.get(
                                    f"choice_db_id_{dom_id}_{c_index}"
                                ),
                                "is_correct": c_index in correct_indices,
                            }
                        )

                questions_data.append(
                    {
                        "dom_id": dom_id,
                        "db_id": db_id,
                        "text": q_text,
                        "type": q_type,
                        "tags": q_tags,
                        "choices": choices,
                    }
                )

        errors = []
        if not questions_data:
            errors.append("Add at least one question before saving.")

        for q in questions_data:
            if q["type"] != "text":
                min_required = 2 if q["type"] == "single" else 3
                if len(q["choices"]) < min_required:
                    errors.append(
                        f"Question '{q['text'] or 'Untitled'}' needs at least {min_required} choices."
                    )

        if errors:
            for e in errors:
                messages.error(request, e)
            quiz_json = {"title": title, "questions": []}
            for q in questions_data:
                quiz_json["questions"].append(
                    {
                        "id": q.get("db_id") or "",
                        "text": q["text"],
                        "type": q["type"],
                        "tags": q["tags"],
                        "choices": [
                            {
                                "id": c.get("db_id") or "",
                                "text": c["text"],
                                "is_correct": c["is_correct"],
                            }
                            for c in q["choices"]
                        ],
                    }
                )
            return render_form(quiz_json)

        # All validation passed: apply changes
        if quiz:
            quiz.title = title
            quiz.save()
        else:
            quiz = Quiz.objects.create(teacher=request.user, title=title)

        kept_question_ids = []

        for q in questions_data:
            db_id = q.get("db_id")
            if db_id:
                question = Question.objects.get(id=db_id)
                question.text = q["text"]
                question.question_type = q["type"]
                question.tags = q["tags"]
                question.save()
                kept_question_ids.append(int(db_id))
            else:
                question = Question.objects.create(
                    quiz=quiz,
                    text=q["text"],
                    question_type=q["type"],
                    tags=q["tags"],
                )
                kept_question_ids.append(question.id)

            if q["type"] != "text":
                kept_choice_ids = []
                for c in q["choices"]:
                    c_db = c.get("db_id")
                    if c_db:
                        choice = Choice.objects.get(id=c_db)
                        choice.text = c["text"]
                        choice.is_correct = c["is_correct"]
                        choice.save()
                        kept_choice_ids.append(int(c_db))
                    else:
                        choice = Choice.objects.create(
                            question=question,
                            text=c["text"],
                            is_correct=c["is_correct"],
                        )
                        kept_choice_ids.append(choice.id)

                if db_id:
                    question.choices.exclude(id__in=kept_choice_ids).delete()

        if kept_question_ids:
            quiz.questions.exclude(id__in=kept_question_ids).delete()

        return redirect("quizzes")

    # GET REQUEST: Prepare data for the frontend
    return render_form(serialize_quiz(quiz))


@login_required
def quiz_detail(request, quiz_id):
    """Display quiz content for teachers (view and edit options)."""
    quiz = get_object_or_404(Quiz, id=quiz_id)

    # Only the teacher who created the quiz can view its details
    if request.user != quiz.teacher:
        return redirect("home")

    context = {
        "quiz": quiz,
        "questions": quiz.questions.all(),
    }
    return render(request, "core/quiz_detail.html", context)


@login_required
def quiz_submissions(request, quiz_id):
    """List all submissions for a quiz (teacher only)."""
    quiz = get_object_or_404(Quiz, id=quiz_id)
    if request.user != quiz.teacher:
        return redirect("home")

    submissions = (
        QuizResult.objects.filter(quiz=quiz)
        .select_related("student")
        .order_by("-submitted_at")
    )

    return render(
        request,
        "core/quiz_submissions.html",
        {"quiz": quiz, "submissions": submissions},
    )


@login_required
def all_submissions(request):
    """List pending submissions across all quizzes for the teacher."""
    if not request.user.is_teacher:
        return redirect("home")

    pending = (
        QuizResult.objects.filter(
            quiz__teacher=request.user, reviewed_score__isnull=True
        )
        .select_related("student", "quiz")
        .order_by("-submitted_at")
    )

    reviewed = (
        QuizResult.objects.filter(
            quiz__teacher=request.user, reviewed_score__isnull=False
        )
        .select_related("student", "quiz")
        .order_by("-submitted_at")
    )

    return render(
        request,
        "core/pending_submissions.html",
        {"pending_submissions": pending, "reviewed_submissions": reviewed},
    )


@login_required
def review_submission(request, result_id):
    """View and optionally adjust score/feedback for a submission (teacher only)."""
    result = get_object_or_404(
        QuizResult.objects.select_related("quiz", "student"), id=result_id
    )
    if request.user != result.quiz.teacher:
        return redirect("home")

    if request.method == "POST":
        new_score = request.POST.get("score")
        feedback = request.POST.get("feedback", "")
        passed = request.POST.get("passed") == "on"

        try:
            if new_score is not None and new_score != "":
                result.reviewed_score = float(new_score)
        except ValueError:
            pass  # keep previous score if invalid input

        result.feedback = feedback
        result.passed = passed
        result.save()
        return redirect("quiz_submissions", quiz_id=result.quiz.id)

    # Build grouped answers per question (so multiple selections show together)
    raw_answers = (
        StudentAnswer.objects.filter(quiz_result=result)
        .select_related("question", "selected_choice")
        .order_by("question__id")
    )

    grouped = []
    answers_by_q = {}
    for ans in raw_answers:
        answers_by_q.setdefault(ans.question_id, []).append(ans)

    for question in result.quiz.questions.prefetch_related("choices").all():
        q_answers = answers_by_q.get(question.id, [])
        entry = {
            "question": question,
            "type": question.question_type,
            "is_correct": False,
            "answer_text": "",
            "choices": [],
        }

        if question.question_type == "text":
            if q_answers:
                entry["answer_text"] = q_answers[0].answer_text
                entry["is_correct"] = any(a.is_correct for a in q_answers)
        else:
            selected_ids = {
                a.selected_choice_id for a in q_answers if a.selected_choice_id
            }
            entry["is_correct"] = any(a.is_correct for a in q_answers)
            entry["choices"] = [
                {
                    "id": c.id,
                    "text": c.text,
                    "is_correct": c.is_correct,
                    "selected": c.id in selected_ids,
                }
                for c in question.choices.all()
            ]

        grouped.append(entry)

    return render(
        request,
        "core/review_submission.html",
        {
            "result": result,
            "answers": grouped,
            "read_only": False,
            "back_url": reverse("quiz_submissions", args=[result.quiz.id]),
        },
    )


@login_required
def view_submission(request, result_id):
    """Allow students to view their own submission answers and scores."""
    result = get_object_or_404(
        QuizResult.objects.select_related("quiz", "student"), id=result_id
    )
    if request.user != result.student:
        return redirect("home")

    raw_answers = (
        StudentAnswer.objects.filter(quiz_result=result)
        .select_related("question", "selected_choice")
        .order_by("question__id")
    )

    grouped = []
    answers_by_q = {}
    for ans in raw_answers:
        answers_by_q.setdefault(ans.question_id, []).append(ans)

    for question in result.quiz.questions.prefetch_related("choices").all():
        q_answers = answers_by_q.get(question.id, [])
        entry = {
            "question": question,
            "type": question.question_type,
            "is_correct": False,
            "answer_text": "",
            "choices": [],
        }

        if question.question_type == "text":
            if q_answers:
                entry["answer_text"] = q_answers[0].answer_text
                entry["is_correct"] = any(a.is_correct for a in q_answers)
        else:
            selected_ids = {
                a.selected_choice_id for a in q_answers if a.selected_choice_id
            }
            entry["is_correct"] = any(a.is_correct for a in q_answers)
            entry["choices"] = [
                {
                    "id": c.id,
                    "text": c.text,
                    "is_correct": c.is_correct,
                    "selected": c.id in selected_ids,
                }
                for c in question.choices.all()
            ]

        grouped.append(entry)

    return render(
        request,
        "core/review_submission.html",
        {
            "result": result,
            "answers": grouped,
            "read_only": True,
            "back_url": reverse("grades"),
        },
    )


@login_required
def toggle_quiz_visibility(request, quiz_id):
    """Toggle quiz visibility (published/unpublished)."""
    quiz = get_object_or_404(Quiz, id=quiz_id)

    # Only the teacher who created the quiz can toggle visibility
    if request.user != quiz.teacher:
        return redirect("home")

    quiz.is_published = not quiz.is_published
    quiz.save()

    return redirect("quiz_detail", quiz_id=quiz_id)


@login_required
def delete_quiz(request, quiz_id):
    """Delete a quiz (teacher only)."""
    quiz = get_object_or_404(Quiz, id=quiz_id)

    # Only the teacher who created the quiz can delete it
    if request.user != quiz.teacher:
        return redirect("home")

    if request.method == "POST":
        quiz.delete()
        return redirect("home")

    # GET request: show confirmation page
    context = {"quiz": quiz}
    return render(request, "core/delete_quiz.html", context)


@login_required
def take_quiz(request, quiz_id):
    # Fetch the quiz object or return 404
    try:
        quiz = Quiz.objects.get(id=quiz_id)
    except Quiz.DoesNotExist:
        return redirect("home")

    # Students must be enrolled to access the quiz page
    if not request.user.is_teacher:
        if not StudentEnrollment.objects.filter(
            student=request.user, quiz=quiz
        ).exists():
            return redirect("home")

    # Prevent students from taking the same quiz multiple times
    if not request.user.is_teacher:
        existing_result = QuizResult.objects.filter(
            student=request.user, quiz=quiz
        ).first()
        if existing_result:
            return redirect("view_submission", result_id=existing_result.id)

    if request.method == "POST":
        # For students, block submissions when quiz is hidden
        if not request.user.is_teacher and not quiz.is_published:
            return redirect("home")

        score = 0
        total_questions = 0

        # Create the quiz result first
        quiz_result = QuizResult.objects.create(
            student=request.user, quiz=quiz, score=0
        )

        # Calculate score and save individual answers
        for question in quiz.questions.all():
            is_correct = False

            if question.question_type == "text":
                # Text questions: partial credit per matched keyword
                text_answer = request.POST.get(f"answer_{question.id}", "").strip()

                matched_keywords = 0
                total_keywords = 0
                if question.tags and text_answer:
                    keywords = [
                        tag.strip().lower()
                        for tag in question.tags.split(",")
                        if tag.strip()
                    ]
                    answer_lower = text_answer.lower()
                    total_keywords = len(keywords)
                    matched_keywords = sum(
                        1 for keyword in keywords if keyword in answer_lower
                    )

                partial_score = 0
                if total_keywords > 0:
                    partial_score = matched_keywords / total_keywords
                    is_correct = matched_keywords == total_keywords

                StudentAnswer.objects.create(
                    quiz_result=quiz_result,
                    question=question,
                    answer_text=text_answer,
                    is_correct=is_correct,
                )

                score += partial_score
                total_questions += 1

            elif question.question_type == "single":
                # Single choice: check if the selected choice is correct
                selected_choice_ids = request.POST.getlist(f"answer_{question.id}")

                if selected_choice_ids:
                    selected_choice_id = selected_choice_ids[0]
                    try:
                        selected_choice = Choice.objects.get(id=selected_choice_id)
                        is_correct = selected_choice.is_correct

                        # Save the student answer
                        StudentAnswer.objects.create(
                            quiz_result=quiz_result,
                            question=question,
                            selected_choice=selected_choice,
                            is_correct=is_correct,
                        )

                        if is_correct:
                            score += 1
                    except Choice.DoesNotExist:
                        StudentAnswer.objects.create(
                            quiz_result=quiz_result, question=question, is_correct=False
                        )
                else:
                    StudentAnswer.objects.create(
                        quiz_result=quiz_result, question=question, is_correct=False
                    )

                total_questions += 1

            elif question.question_type == "multiple":
                # Multiple choice: all correct choices must be selected, and no incorrect ones
                selected_choice_ids = request.POST.getlist(f"answer_{question.id}")
                correct_choices = set(
                    question.choices.filter(is_correct=True).values_list(
                        "id", flat=True
                    )
                )
                selected_choices = set(int(cid) for cid in selected_choice_ids if cid)

                is_correct = correct_choices == selected_choices

                # Save answers for each selected choice
                for choice_id in selected_choice_ids:
                    try:
                        choice = Choice.objects.get(id=choice_id)
                        StudentAnswer.objects.create(
                            quiz_result=quiz_result,
                            question=question,
                            selected_choice=choice,
                            is_correct=is_correct,
                        )
                    except Choice.DoesNotExist:
                        pass

                if is_correct:
                    score += 1
                total_questions += 1

        # Calculate percentage and round to 2 decimals to avoid long floats
        final_score = (
            round((score / total_questions) * 100, 2) if total_questions > 0 else 0
        )

        # Update the quiz result with the final score
        quiz_result.score = final_score
        quiz_result.save()

        return redirect("home")

    # GET request: render quiz (students may view even if hidden, but cannot submit)
    allow_take = quiz.is_published or request.user.is_teacher
    return render(
        request, "core/take_quiz.html", {"quiz": quiz, "allow_take": allow_take}
    )


@login_required
def link_quiz(request):
    """Allow students to link/enroll in a quiz using the code."""
    if request.user.is_teacher:
        return redirect("home")

    error_message = None
    success_message = None

    if request.method == "POST":
        code = request.POST.get("code", "").strip().lower()

        if not code:
            error_message = "Please enter a quiz code."
        else:
            try:
                quiz = Quiz.objects.get(code=code)

                # Check if already enrolled
                if StudentEnrollment.objects.filter(
                    student=request.user, quiz=quiz
                ).exists():
                    error_message = "You are already enrolled in this quiz."
                else:
                    # Create enrollment
                    StudentEnrollment.objects.create(student=request.user, quiz=quiz)
                    return redirect("home")
            except Quiz.DoesNotExist:
                error_message = "Invalid quiz code. Please check and try again."

    return render(
        request,
        "core/link_quiz.html",
        {
            "error_message": error_message,
            "success_message": success_message,
        },
    )
