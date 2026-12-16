"""Reusable validators for uploads and URLs."""

import os
from urllib.parse import urlparse

from django.core.exceptions import ValidationError

MAX_UPLOAD_MB = 5

# First bytes of each accepted file type. Extensions alone are trivially
# spoofed, so the content is checked as well.
_SIGNATURES = {
    "pdf": (b"%PDF-",),
    "docx": (b"PK\x03\x04",),
    "png": (b"\x89PNG\r\n\x1a\n",),
    "jpg": (b"\xff\xd8\xff",),
    "jpeg": (b"\xff\xd8\xff",),
}


def validate_upload(uploaded_file, allowed_extensions, max_mb=MAX_UPLOAD_MB):
    """Validate size, extension and file signature of an uploaded file."""
    extension = os.path.splitext(uploaded_file.name)[1].lstrip(".").lower()
    if extension not in allowed_extensions:
        allowed = ", ".join(e.upper() for e in allowed_extensions)
        raise ValidationError(f"Unsupported file type. Allowed types: {allowed}.")

    if uploaded_file.size > max_mb * 1024 * 1024:
        raise ValidationError(f"File is too large. The maximum size is {max_mb} MB.")
    if uploaded_file.size == 0:
        raise ValidationError("The uploaded file is empty.")

    header = uploaded_file.read(8)
    uploaded_file.seek(0)
    if not any(header.startswith(sig) for sig in _SIGNATURES[extension]):
        raise ValidationError("The file content does not match its extension.")


def validate_github_url(value):
    """Accept only https://github.com/<user>[/...] style links."""
    parsed = urlparse(value)
    host = (parsed.hostname or "").lower()
    if host not in {"github.com", "www.github.com"} or not parsed.path.strip("/"):
        raise ValidationError("Enter a valid GitHub link, e.g. https://github.com/username")