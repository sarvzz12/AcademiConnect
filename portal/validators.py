from pathlib import Path

ALLOWED_ACADEMIC_EXTENSIONS = {'.pdf', '.doc', '.docx', '.ppt', '.pptx', '.xls', '.xlsx', '.txt', '.zip', '.jpg', '.jpeg', '.png'}
ALLOWED_CHAT_EXTENSIONS = {'.pdf', '.doc', '.docx', '.jpg', '.jpeg', '.png'}
ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}


def validate_uploaded_file(uploaded_file, allowed_extensions=None, max_size_mb=10):
    """Validate uploaded file extension and size. Returns (is_valid, error_message)."""
    if not uploaded_file:
        return True, None

    if allowed_extensions is None:
        allowed_extensions = ALLOWED_ACADEMIC_EXTENSIONS

    ext = Path(uploaded_file.name).suffix.lower()
    if ext not in allowed_extensions:
        allowed_list = ', '.join(sorted(e.lstrip('.').upper() for e in allowed_extensions))
        return False, f"File type '{ext or 'unknown'}' is not allowed. Allowed types: {allowed_list}."

    max_bytes = max_size_mb * 1024 * 1024
    if uploaded_file.size > max_bytes:
        return False, f"File size exceeds the {max_size_mb} MB limit."

    return True, None
