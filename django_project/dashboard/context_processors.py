from .models import Student


def current_student(request):
    """Makes `current_student` available in every template (used by the navbar)."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {"current_student": None}

    if not hasattr(request, "_current_student"):
        request._current_student = Student.objects.filter(user=user).first()
    return {"current_student": request._current_student}
