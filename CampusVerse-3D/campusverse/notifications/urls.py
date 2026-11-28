from django.urls import path

from . import views

app_name = "notifications"

urlpatterns = [
    path("", views.center, name="center"),
    path("<int:pk>/open/", views.open_notification, name="open"),
    path("<int:pk>/read/", views.mark_read, name="read"),
    path("<int:pk>/delete/", views.delete_notification, name="delete"),
    path("read-all/", views.mark_all_read, name="read_all"),
]
