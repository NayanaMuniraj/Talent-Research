from django.urls import path

from . import panel, views

app_name = "common"

urlpatterns = [
    path("", views.AdminDashboardView.as_view(), name="admin_dashboard"),
    path("slots/", views.create_slots, name="create_slots"),
    path("settings/", panel.portal_settings, name="settings"),
    path("questions/", panel.question_list, name="questions"),
    path("questions/add/", panel.question_edit, name="question_add"),
    path("questions/<int:pk>/", panel.question_edit, name="question_edit"),
    path("reviews/<int:pk>/", panel.review, name="review"),
    path("candidates/", views.candidate_list, name="candidates"),
    path("candidates/<int:pk>/", views.candidate_detail, name="candidate_detail"),
]
