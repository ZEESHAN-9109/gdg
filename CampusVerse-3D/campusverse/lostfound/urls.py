from django.urls import path

from . import views

app_name = "lostfound"

urlpatterns = [
    path("", views.item_list, name="list"),
    path("report/", views.item_create, name="create"),
    path("moderation/", views.moderation, name="moderation"),
    path("<int:pk>/", views.item_detail, name="detail"),
    path("<int:pk>/edit/", views.item_edit, name="edit"),
    path("<int:pk>/claim/", views.claim_submit, name="claim"),
    path("<int:pk>/returned/", views.mark_returned, name="returned"),
    path("<int:pk>/moderate/", views.moderate_action, name="moderate"),
    path("claims/<int:pk>/<str:decision>/", views.claim_review, name="claim_review"),
]
