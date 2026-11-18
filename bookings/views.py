import logging

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import DatabaseError, IntegrityError, transaction
from django.db.models import Avg, Count, F, Max, Min, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from rooms.models import Room

from .forms import BookingFilterForm, BookingForm
from .models import Booking


def booking_list(request):
    data = (
        request.GET.copy()
        if request.GET
        else {"status": Booking.Status.ACTIVE, "sort": "booking_date"}
    )
    form = BookingFilterForm(data)
    bookings = Booking.objects.none()
    if form.is_valid():
        values = form.cleaned_data
        bookings = Booking.objects.all()
        for field in ["room", "user", "status"]:
            if values.get(field):
                bookings = bookings.filter(**{field: values[field]})
        for source, lookup in [
            ("date", "booking_date"),
            ("date_from", "booking_date__gte"),
            ("date_to", "booking_date__lte"),
        ]:
            if values.get(source):
                bookings = bookings.filter(**{lookup: values[source]})
        if values.get("q"):
            bookings = bookings.filter(
                Q(room__name__icontains=values["q"]) | Q(user__name__icontains=values["q"])
            )
        bookings = bookings.order_by(values.get("sort") or "booking_date", "pk")
    bookings = bookings.annotate(room_name=F("room__name"), user_name=F("user__name")).values(
        "pk", "booking_date", "room_name", "user_name", "status"
    )
    page = Paginator(bookings, 5).get_page(request.GET.get("page"))
    return render(request, "bookings/booking_list.html", {"form": form, "page_obj": page})


def booking_detail(request, pk):
    return render(
        request,
        "bookings/detail.html",
        {"booking": get_object_or_404(Booking.objects.with_details(), pk=pk)},
    )


def statistics(request):
    totals = Booking.objects.aggregate(
        total=Count("pk"),
        active=Count("pk", filter=Q(status=Booking.Status.ACTIVE)),
        cancelled=Count("pk", filter=Q(status=Booking.Status.CANCELLED)),
        completed=Count("pk", filter=Q(status=Booking.Status.COMPLETED)),
    )
    rooms = Room.objects.annotate(
        bookings_count=Count("bookings", filter=Q(bookings__status=Booking.Status.ACTIVE))
    ).order_by("-bookings_count", "name")
    capacity = Room.objects.aggregate(
        total=Sum("capacity"),
        average=Avg("capacity"),
        minimum=Min("capacity"),
        maximum=Max("capacity"),
    )
    return render(
        request,
        "bookings/statistics.html",
        {"statistics": rooms, "totals": totals, "capacity": capacity},
    )


@require_http_methods(["GET", "POST"])
def booking_edit(request, pk=None):
    booking = get_object_or_404(Booking, pk=pk) if pk else None
    form = BookingForm(request.POST if request.method == "POST" else None, instance=booking)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                saved = form.save()
        except IntegrityError:
            form.add_error(None, "Помещение уже занято. Обновите данные и выберите другую дату.")
        except DatabaseError:
            logging.getLogger(__name__).exception("Не удалось сохранить бронирование")
            form.add_error(None, "Не удалось сохранить данные. Повторите попытку позже.")
        else:
            messages.success(request, "Бронирование сохранено.")
            return redirect(saved)
    return render(
        request,
        "bookings/form.html",
        {
            "form": form,
            "title": "Изменить бронирование" if pk else "Новое бронирование",
        },
    )


@require_http_methods(["GET", "POST"])
def booking_cancel(request, pk):
    booking = get_object_or_404(Booking.objects.with_details(), pk=pk)
    if request.method == "POST":
        changed = Booking.objects.filter(pk=pk, status=Booking.Status.ACTIVE).update(
            status=Booking.Status.CANCELLED
        )
        messages.info(
            request,
            "Бронирование отменено." if changed else "Бронирование уже не активно.",
        )
        return redirect(booking)
    return render(request, "bookings/cancel.html", {"booking": booking})
