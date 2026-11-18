from django.urls import include, path
from django.views.generic import RedirectView


urlpatterns = [
    path("", RedirectView.as_view(pattern_name="rooms:list", permanent=False)),
    path("rooms/", include("rooms.urls")),
    path("bookings/", include("bookings.urls")),
]
