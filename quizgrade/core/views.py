from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from .forms import SignUpForm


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
    return render(request, "core/home.html", {"is_teacher": request.user.is_teacher})
