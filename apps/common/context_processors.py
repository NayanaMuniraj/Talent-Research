from django.conf import settings


def site_context(request):
    """Expose a few project-wide values to every template."""
    return {
        "SITE_NAME": settings.SITE_NAME,
        "DEBUG": settings.DEBUG,
    }
