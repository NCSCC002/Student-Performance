"""
Reusable validators for the Student Performance Portal.

They are plain functions so they can be used both on model fields
(server-side, always enforced) and in forms.
"""

import re
from datetime import date
from pathlib import Path

from django.core.exceptions import ValidationError

MAX_IMAGE_SIZE_MB = 2
ALLOWED_IMAGE_EXTENSIONS = ("jpg", "jpeg", "png", "webp")


def validate_mark(value):
    """Marks and attendance must be between 0 and 100."""
    if value < 0 or value > 100:
        raise ValidationError("Value must be between 0 and 100.")


def validate_person_name(value):
    """A person's name: at least 2 characters and no digits."""
    value = (value or "").strip()
    if len(value) < 2:
        raise ValidationError("Name must contain at least 2 characters.")
    if any(ch.isdigit() for ch in value):
        raise ValidationError("Name cannot contain numbers.")


def validate_phone(value):
    """Optional phone number: 10-13 digits with an optional leading +."""
    if value and not re.fullmatch(r"\+?\d{10,13}", value):
        raise ValidationError(
            "Enter a valid phone number (10-13 digits, optional leading +)."
        )


def validate_not_future(value):
    """Dates such as date of birth cannot be in the future."""
    if value and value > date.today():
        raise ValidationError("Date cannot be in the future.")


def validate_image_extension(image):
    """Only common web image formats are accepted."""
    extension = Path(image.name).suffix.lower().lstrip(".")
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            "Unsupported image type. Allowed: "
            + ", ".join(ALLOWED_IMAGE_EXTENSIONS).upper()
            + "."
        )


def validate_image_size(image):
    """Uploaded images must be smaller than MAX_IMAGE_SIZE_MB."""
    try:
        size = image.size
    except (OSError, ValueError):
        # File already stored but missing on disk - nothing to check.
        return
    if size > MAX_IMAGE_SIZE_MB * 1024 * 1024:
        raise ValidationError(
            f"Image is too large. Maximum size is {MAX_IMAGE_SIZE_MB} MB."
        )
