from .roles import ADMIN, FACULTY, STUDENT, role_of


def role(request):
    r = role_of(request.user)
    return {
        "user_role": r,
        "is_admin_role": r == ADMIN,
        "is_faculty_role": r == FACULTY,
        "is_student_role": r == STUDENT,
    }
