from django.shortcuts import get_object_or_404, render

from bookings.models import Booking
from .forms import AvailabilityForm
from .models import Room


def room_list(request):
    return render(request, 'rooms/room_list.html', {'rooms': Room.objects.all()})


def room_detail(request, slug):
    return render(request, 'rooms/detail.html', {'room': get_object_or_404(Room, slug=slug)})


def available_rooms(request):
    form = AvailabilityForm(request.GET if request.GET else None)
    rooms = Room.objects.none()
    if form.is_bound and form.is_valid():
        occupied = Booking.objects.active().filter(booking_date=form.cleaned_data['date']).values_list('room_id', flat=True)
        rooms = Room.objects.exclude(pk__in=occupied)
    return render(request, 'rooms/available.html', {'form': form, 'rooms': rooms})
