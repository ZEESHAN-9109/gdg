from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

from campus import dashboard

admin.site.site_header = "CampusVerse 3D — Data Console"
admin.site.site_title = "CampusVerse 3D"

urlpatterns = [
    path("", include("campus.urls")),
    path("accounts/", include("accounts.urls")),
    path("dashboard/", dashboard.dashboard_router, name="dashboard"),
    path("dashboard/student/", dashboard.student_dashboard, name="dashboard_student"),
    path("dashboard/faculty/", dashboard.faculty_dashboard, name="dashboard_faculty"),
    path("dashboard/admin/", dashboard.admin_dashboard, name="dashboard_admin"),
    path("schedule/", include("scheduler.urls")),
    path("events/", include("events.urls")),
    path("lost-found/", include("lostfound.urls")),
    path("notifications/", include("notifications.urls")),
    path("django-admin/", admin.site.urls),
    # Uploaded media (item photos). Served by Django so the app runs with zero extra infra.
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
]

handler404 = "campus.views.error_404"
