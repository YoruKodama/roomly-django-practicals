from django.urls import path

from . import views

app_name = "rooms"
urlpatterns = [
    path("", views.room_list, name="list"),
    path("available/", views.available_rooms, name="available"),
    path("<slug:slug>/image/", views.room_image, name="image"),
    path("<slug:slug>/", views.room_detail, name="detail"),
]
