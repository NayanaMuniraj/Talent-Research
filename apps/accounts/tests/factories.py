"""Shared helpers for the test-suite."""

from django.contrib.auth import get_user_model

User = get_user_model()

VALID_PASSWORD = "Str0ng-Passw0rd!42"


def make_user(role=User.Roles.CANDIDATE, email=None, password=VALID_PASSWORD, **extra):
    email = email or f"{role}@example.com"
    return User.objects.create_user(
        email=email,
        password=password,
        first_name=role.title(),
        last_name="Tester",
        role=role,
        **extra,
    )


def registration_payload(**overrides):
    data = {
        "first_name": "Asha",
        "last_name": "Rao",
        "email": "asha.rao@example.com",
        "role": User.Roles.CANDIDATE,
        "phone": "9999999999",
        "password1": VALID_PASSWORD,
        "password2": VALID_PASSWORD,
    }
    data.update(overrides)
    return data
