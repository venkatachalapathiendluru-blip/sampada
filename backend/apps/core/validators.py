from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator


MAX_UPLOAD_SIZE = 10 * 1024 * 1024
ALLOWED_DOCUMENT_EXTENSIONS = ("pdf", "jpg", "jpeg", "png", "webp")


def validate_upload(file):
    """Apply a conservative size and extension policy to user-supplied files.

    This is intentionally shared by all document and project image models so a
    newly added upload surface cannot silently bypass the production policy.
    Existing stored files are not changed by adding this validator.
    """

    if not file:
        return
    try:
        size = file.size
    except (FileNotFoundError, OSError):
        # Model validation may run against a reference to a file that is stored
        # outside the test filesystem or has already been moved by storage.
        # Do not invalidate that historical reference; enforce size on new
        # uploads where the content is available.
        size = None
    if size is not None and size > MAX_UPLOAD_SIZE:
        raise ValidationError("Files must be 10 MB or smaller.")
    FileExtensionValidator(allowed_extensions=ALLOWED_DOCUMENT_EXTENSIONS)(file)

    # Check the leading bytes when content is available. This catches a renamed
    # executable or HTML file before it reaches persistent media storage while
    # still allowing validation of historical references whose storage is not
    # mounted in the current process.
    try:
        position = file.tell()
        header = file.read(12)
        file.seek(position)
    except (AttributeError, FileNotFoundError, OSError):
        return
    extension = upload_extension(getattr(file, "name", ""))
    valid = {
        "pdf": header.startswith(b"%PDF-"),
        "png": header.startswith(b"\x89PNG\r\n\x1a\n"),
        "jpg": header.startswith(b"\xff\xd8\xff"),
        "jpeg": header.startswith(b"\xff\xd8\xff"),
        "webp": header.startswith(b"RIFF") and header[8:12] == b"WEBP",
    }
    if extension in valid and not valid[extension]:
        raise ValidationError("The file content does not match its extension.")


def upload_extension(path):
    return Path(path).suffix.lower().lstrip(".")
