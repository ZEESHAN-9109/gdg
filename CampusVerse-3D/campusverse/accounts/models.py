from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Profile(models.Model):
    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        FACULTY = "faculty", "Faculty"
        ADMIN = "admin", "Administrator"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.STUDENT, db_index=True)
    department = models.CharField(max_length=100, blank=True)
    year_of_study = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(6)]
    )
    student_id = models.CharField("Student / staff ID", max_length=30, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    interests = models.CharField(
        max_length=200, blank=True, help_text="Comma-separated event categories used for recommendations."
    )
    bio = models.TextField(max_length=500, blank=True)

    class Meta:
        permissions = [("manage_users", "Can manage users and roles")]

    def __str__(self):
        return f"{self.user.get_username()} ({self.get_role_display()})"

    @property
    def interest_list(self):
        return [i for i in (self.interests or "").split(",") if i]

    @property
    def initials(self):
        u = self.user
        name = (u.get_full_name() or u.get_username()).split()
        return "".join(p[0] for p in name[:2]).upper()
