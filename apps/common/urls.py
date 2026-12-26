from django.urls import path

from . import views

app_name = "common"

urlpatterns = [
    path("", views.AdminDashboardView.as_view(), name="admin_dashboard"),
    path("slots/", views.create_slots, name="create_slots"),
    path("candidates/", views.candidate_list, name="candidates"),
    path("candidates/<int:pk>/", views.candidate_detail, name="candidate_detail"),
]
