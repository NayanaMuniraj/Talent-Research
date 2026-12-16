from django.urls import path

from . import views

app_name = "assessments"

urlpatterns = [
    path("", views.test_home, name="home"),
    path("<int:pk>/start/", views.start_test, name="start"),
    path("<int:pk>/", views.take_test, name="take"),
    path("<int:pk>/result/", views.result, name="result"),
]
