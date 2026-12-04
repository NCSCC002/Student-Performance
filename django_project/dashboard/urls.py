from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [

    # ---------- public pages ----------
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("campus/", views.campus, name="campus"),

    # ---------- authentication ----------
    path("register/", views.student_register, name="student_register"),
    path("login/", views.StudentLoginView.as_view(), name="student_login"),
    # Logging out must be a POST request (the navbar button is a small form)
    path("logout/", auth_views.LogoutView.as_view(), name="student_logout"),

    path(
        "password-change/",
        auth_views.PasswordChangeView.as_view(
            template_name="dashboard/auth/password_change.html"
        ),
        name="password_change",
    ),
    path(
        "password-change/done/",
        auth_views.PasswordChangeDoneView.as_view(
            template_name="dashboard/auth/password_change_done.html"
        ),
        name="password_change_done",
    ),

    # password reset (the e-mail is printed in the terminal in development)
    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="dashboard/auth/password_reset_form.html",
            email_template_name="dashboard/auth/password_reset_email.txt",
            subject_template_name="dashboard/auth/password_reset_subject.txt",
        ),
        name="password_reset",
    ),
    path(
        "password-reset/sent/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="dashboard/auth/password_reset_done.html"
        ),
        name="password_reset_done",
    ),
    path(
        "reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="dashboard/auth/password_reset_confirm.html"
        ),
        name="password_reset_confirm",
    ),
    path(
        "reset/done/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="dashboard/auth/password_reset_complete.html"
        ),
        name="password_reset_complete",
    ),

    # ---------- student area ----------
    path("dashboard/", views.dashboard, name="dashboard"),
    path("profile/", views.profile, name="profile"),
    path("profile/edit/", views.profile_edit, name="profile_edit"),

    # ---------- students (staff CRUD) ----------
    path("students/", views.student_list, name="student_list"),
    path("students/add/", views.student_create, name="student_create"),
    path("students/<int:pk>/", views.student_detail, name="student_detail"),
    path("students/<int:pk>/edit/", views.student_update, name="student_update"),
    path("students/<int:pk>/delete/", views.student_delete, name="student_delete"),
    path("analytics/", views.analytics, name="analytics"),

    # ---------- activities ----------
    path("activities/", views.activity_list, name="activity_list"),
    path("activities/add/", views.activity_create, name="activity_create"),
    path("activities/<int:pk>/", views.activity_detail, name="activity_detail"),
    path("activities/<int:pk>/edit/", views.activity_update, name="activity_update"),
    path("activities/<int:pk>/delete/", views.activity_delete, name="activity_delete"),
]
