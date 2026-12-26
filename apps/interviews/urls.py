from django.urls import path

from . import views

app_name = "interviews"

urlpatterns = [
    path("", views.home, name="home"),
    path("pay/", views.pay, name="pay"),
    path("confirm/", views.confirm, name="confirm"),
    path("webhook/", views.webhook, name="webhook"),
    path("slots/<int:pk>/book/", views.book, name="book"),
    path("test/", views.start_test, name="test"),
    path("<int:pk>/video/", views.video, name="video"),
]
