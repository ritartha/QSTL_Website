import re

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator

GSTIN_RE = re.compile(r"^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")
PIN_RE = re.compile(r"^\d{6}$")
PHONE_RE = re.compile(r"^\+?\d[\d\s-]{7,14}$")

IMAGE_EXT = ["jpg", "jpeg", "png", "webp"]
DOC_EXT = ["pdf", "docx", "xlsx", "png", "jpg", "jpeg", "step", "stp"]
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_DOC_BYTES = 15 * 1024 * 1024


def validate_gstin(value):
    if value and not GSTIN_RE.match(value.upper()):
        raise ValidationError("Enter a valid 15-character GSTIN.")


def validate_pin(value):
    if not PIN_RE.match(value or ""):
        raise ValidationError("Enter a valid 6-digit PIN code.")


def validate_phone(value):
    if value and not PHONE_RE.match(value):
        raise ValidationError("Enter a valid phone number.")


def _check_size(f, limit):
    if f.size > limit:
        raise ValidationError(f"File too large; limit is {limit // (1024 * 1024)} MB.")


def validate_image_size(f):
    _check_size(f, MAX_IMAGE_BYTES)


def validate_doc_size(f):
    _check_size(f, MAX_DOC_BYTES)


image_extension_validator = FileExtensionValidator(IMAGE_EXT)
doc_extension_validator = FileExtensionValidator(DOC_EXT)
datasheet_extension_validator = FileExtensionValidator(["pdf"])
