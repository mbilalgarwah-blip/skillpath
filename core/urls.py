from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path(
        "login/",
        auth_views.LoginView.as_view(template_name="registration/login.html"),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("discover/", views.discover, name="discover"),
    path("careers/", views.career_list, name="career_list"),
    # Keep this above the <slug:slug> route, otherwise "request" is read as a slug.
    path("careers/request/", views.career_request, name="career_request"),
    path("careers/<slug:slug>/", views.career_detail, name="career_detail"),
    path("careers/<slug:slug>/choose/", views.choose_career, name="choose_career"),
    path("my-requests/", views.my_requests, name="my_requests"),
    path("assessment/", views.assessment, name="assessment"),
    path("assessment/quiz/", views.quiz, name="quiz"),
    path("interests/request/", views.interest_request, name="interest_request"),
    path(
        "interests/rate/",
        views.rate_extra_interests,
        name="rate_extra_interests",
    ),
    path("recommendations/", views.recommendations, name="recommendations"),
    path("skills/", views.skill_assessment, name="skill_assessment"),
    path("skills/gaps/", views.skill_gap, name="skill_gap"),
    path("roadmap/", views.roadmap, name="roadmap"),
    path("roadmap/update/", views.update_roadmap_status, name="update_roadmap_status"),
]
