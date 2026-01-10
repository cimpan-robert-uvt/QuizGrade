"""
URL configuration for quizgrade project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static
from core import views

urlpatterns = [
    path("admin/", admin.site.urls),
    # Custom Views
    path("", views.index, name="index"),
    path("register/", views.register, name="register"),
    path("profile/", views.profile, name="profile"),
    path("profile/delete/", views.delete_account, name="delete_account"),
    path("home/", views.home, name="home"),
    path("create-quiz/", views.create_quiz, name="create_quiz"),
    path("edit-quiz/<int:quiz_id>/", views.edit_quiz, name="edit_quiz"),
    path("quiz/<int:quiz_id>/", views.quiz_detail, name="quiz_detail"),
    path(
        "quiz/<int:quiz_id>/toggle-visibility/",
        views.toggle_quiz_visibility,
        name="toggle_quiz_visibility",
    ),
    path(
        "quiz/<int:quiz_id>/submissions/",
        views.quiz_submissions,
        name="quiz_submissions",
    ),
    path(
        "submission/<int:result_id>/review/",
        views.review_submission,
        name="review_submission",
    ),
    path(
        "submission/<int:result_id>/",
        views.view_submission,
        name="view_submission",
    ),
    path("submissions/", views.all_submissions, name="all_submissions"),
    path("quiz/<int:quiz_id>/delete/", views.delete_quiz, name="delete_quiz"),
    path("quizzes/", views.quizzes, name="quizzes"),
    path("take-quiz/<int:quiz_id>/", views.take_quiz, name="take_quiz"),
    path("grades/", views.grades, name="grades"),
    # Built-in Django Login/Logout
    path("link-quiz/", views.link_quiz, name="link_quiz"),
    path("login/", views.custom_login, name="login"),
    path("login-expired/", views.login_expired_redirect, name="login_expired"),
    path("logout/", auth_views.LogoutView.as_view(next_page="index"), name="logout"),
]

# Logic to serve uploaded images during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
