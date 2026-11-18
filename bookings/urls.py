from django.urls import path

from . import views

app_name = "bookings"
urlpatterns = [
    path("", views.booking_list, name="list"),
    path("statistics/", views.statistics, name="statistics"),
    path("create/", views.booking_edit, name="create"),
    path("<int:pk>/edit/", views.booking_edit, name="edit"),
    path("<int:pk>/cancel/", views.booking_cancel, name="cancel"),
    path("<int:pk>/", views.booking_detail, name="detail"),
]
