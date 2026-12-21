import os
from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image


def validate_uploaded_image(uploaded_file):
    """Validate uploaded image extension, size (<= 5 MB), and actual image integrity."""
    if not uploaded_file:
        return uploaded_file

    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext not in settings.ALLOWED_IMAGE_EXTENSIONS:
        allowed = ", ".join(sorted(settings.ALLOWED_IMAGE_EXTENSIONS))
        raise ValidationError(f"Unsupported image format. Allowed types: {allowed}.")

    if uploaded_file.size > settings.FILE_UPLOAD_MAX_MEMORY_SIZE:
        raise ValidationError("Image file size must not exceed 5 MB.")

    try:
        position = uploaded_file.tell()
        img = Image.open(uploaded_file)
        img.verify()
        uploaded_file.seek(position)
    except Exception:
        raise ValidationError("Uploaded file is not a valid image.")

    return uploaded_file
