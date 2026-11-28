from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.urls import reverse

hex_color = RegexValidator(r"^#[0-9A-Fa-f]{6}$", "Use a hex colour like #06B6D4.")

KIND_ICONS = {
    "academic": "bi-building",
    "library": "bi-book",
    "auditorium": "bi-mic",
    "cafeteria": "bi-cup-hot",
    "activity": "bi-people",
    "admin": "bi-bank",
    "sports": "bi-trophy",
    "lab": "bi-cpu",
}


class Building(models.Model):
    class Kind(models.TextChoices):
        ACADEMIC = "academic", "Academic Block"
        LIBRARY = "library", "Library"
        AUDITORIUM = "auditorium", "Auditorium"
        CAFETERIA = "cafeteria", "Cafeteria"
        ACTIVITY = "activity", "Student Activity Center"
        ADMIN = "admin", "Administration"
        SPORTS = "sports", "Sports Complex"
        LAB = "lab", "Research Lab"

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True)
    code = models.CharField(max_length=10, unique=True, help_text="Short code shown on the map, e.g. LIB")
    kind = models.CharField(max_length=20, choices=Kind.choices, db_index=True)
    description = models.TextField(blank=True)
    open_hours = models.CharField(max_length=60, blank=True)
    floors = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(30)])
    is_lost_found_desk = models.BooleanField(
        "Lost & Found collection desk", default=False, help_text="Found items can be collected here."
    )
    # Placement on the 560 x 560 isometric plane of the 3D campus map
    map_x = models.PositiveSmallIntegerField(default=40, validators=[MaxValueValidator(520)])
    map_y = models.PositiveSmallIntegerField(default=40, validators=[MaxValueValidator(520)])
    width = models.PositiveSmallIntegerField(default=100, validators=[MinValueValidator(30), MaxValueValidator(300)])
    depth = models.PositiveSmallIntegerField(default=100, validators=[MinValueValidator(30), MaxValueValidator(300)])
    height = models.PositiveSmallIntegerField(default=80, validators=[MinValueValidator(15), MaxValueValidator(200)])
    color = models.CharField(max_length=7, default="#06B6D4", validators=[hex_color])

    class Meta:
        ordering = ["name"]
        permissions = [("manage_campus", "Can manage campus buildings and classrooms")]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("campus:building_detail", args=[self.slug])

    @property
    def icon(self):
        return KIND_ICONS.get(self.kind, "bi-geo-alt")


class Classroom(models.Model):
    class RoomType(models.TextChoices):
        LECTURE = "lecture", "Lecture Hall"
        LAB = "lab", "Laboratory"
        SEMINAR = "seminar", "Seminar Room"
        STUDIO = "studio", "Studio"

    building = models.ForeignKey(Building, on_delete=models.CASCADE, related_name="classrooms")
    name = models.CharField(max_length=50, help_text="Room number, e.g. A-101")
    floor = models.SmallIntegerField(default=0, validators=[MinValueValidator(-3), MaxValueValidator(30)])
    capacity = models.PositiveSmallIntegerField(default=60, validators=[MinValueValidator(1), MaxValueValidator(2000)])
    room_type = models.CharField(max_length=10, choices=RoomType.choices, default=RoomType.LECTURE)
    has_projector = models.BooleanField(default=True)

    class Meta:
        ordering = ["building__name", "name"]
        constraints = [models.UniqueConstraint(fields=["building", "name"], name="unique_room_per_building")]

    def __str__(self):
        return f"{self.name} · {self.building.code}"
