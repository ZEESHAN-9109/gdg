from django.urls import path

from . import views

app_name = "scheduler"

urlpatterns = [
    path("", views.timetable, name="timetable"),
    path("smart/", views.smart_scheduler, name="smart"),
    path("class/new/", views.class_create, name="class_create"),
    path("class/<int:pk>/edit/", views.class_edit, name="class_edit"),
    path("class/<int:pk>/delete/", views.class_delete, name="class_delete"),
]
