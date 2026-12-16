from django.urls import path

from . import views

app_name = "interviewers"

urlpatterns = [
    path("dashboard/", views.DashboardView.as_view(), name="dashboard"),
    path("profile/edit/", views.ProfileUpdateView.as_view(), name="profile_edit"),
]