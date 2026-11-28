from django.urls import path

from . import views

app_name = "campus"

urlpatterns = [
    path("", views.landing, name="landing"),
    path("campus/map/", views.campus_map, name="map"),
    path("campus/b/<slug:slug>/", views.building_detail, name="building_detail"),
    path("campus/manage/", views.manage_campus, name="manage"),
    path("campus/manage/building/new/", views.building_form, name="building_create"),
    path("campus/manage/building/<slug:slug>/edit/", views.building_form, name="building_edit"),
    path("campus/manage/room/new/", views.classroom_form, name="classroom_create"),
    path("campus/manage/room/<int:pk>/edit/", views.classroom_form, name="classroom_edit"),
    path("campus/manage/<str:kind>/<int:pk>/delete/", views.campus_delete, name="delete"),
]
