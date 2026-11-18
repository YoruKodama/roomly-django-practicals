from datetime import date

from django.core.paginator import Paginator
from django.db.models import Avg, Count, F, Max, Min, Q, Sum
from django.shortcuts import get_object_or_404, render

from rooms.models import Room
from .models import Booking


def booking_list(request):
    bookings = Booking.objects.active()
    query = request.GET.get('q', '').strip()
    if query:
        bookings = bookings.filter(Q(room__name__icontains=query) | Q(user__name__icontains=query))
    selected_date = request.GET.get('date', '')
    if selected_date:
        try:
            bookings = bookings.filter(booking_date=date.fromisoformat(selected_date))
        except ValueError:
            bookings = bookings.none()
    ordering = request.GET.get('sort', 'booking_date')
    if ordering not in ['booking_date', '-booking_date', 'room__name', 'user__name']:
        ordering = 'booking_date'
    bookings = bookings.order_by(ordering, 'pk').annotate(room_name=F('room__name'), user_name=F('user__name')).values('pk', 'booking_date', 'room_name', 'user_name', 'status')
    return render(request, 'bookings/booking_list.html', {'page_obj': Paginator(bookings, 5).get_page(request.GET.get('page'))})


def booking_detail(request, pk):
    return render(request, 'bookings/detail.html', {'booking': get_object_or_404(Booking.objects.with_details(), pk=pk)})


def statistics(request):
    totals = Booking.objects.aggregate(total=Count('pk'), active=Count('pk', filter=Q(status=Booking.Status.ACTIVE)), cancelled=Count('pk', filter=Q(status=Booking.Status.CANCELLED)), completed=Count('pk', filter=Q(status=Booking.Status.COMPLETED)))
    rooms = Room.objects.annotate(bookings_count=Count('bookings', filter=Q(bookings__status=Booking.Status.ACTIVE))).order_by('-bookings_count', 'name')
    capacity = Room.objects.aggregate(total=Sum('capacity'), average=Avg('capacity'), minimum=Min('capacity'), maximum=Max('capacity'))
    return render(request, 'bookings/statistics.html', {'statistics': rooms, 'totals': totals, 'capacity': capacity})
