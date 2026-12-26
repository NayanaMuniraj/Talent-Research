from django.urls import path

from . import views

app_name = "assessments"

urlpatterns = [
    path("", views.test_home, name="home"),
    path("<int:pk>/", views.take_test, name="take"),
    path("<int:pk>/save/", views.save, name="save"),
    path("<int:pk>/result/", views.result, name="result"),
]
