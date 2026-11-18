from django.shortcuts import render

from db.database import get_connection


def room_list(request):
    with get_connection() as connection:
        rooms = connection.execute(
            """
            SELECT id, name, capacity
            FROM rooms
            ORDER BY name
            """
        ).fetchall()
    return render(request, "rooms/room_list.html", {"rooms": rooms})


def available_rooms(request):
    booking_date = request.GET.get("date", "").strip()
    rooms = []
    if booking_date:
        with get_connection() as connection:
            rooms = connection.execute(
                """
                SELECT id, name, capacity
                FROM rooms
                WHERE id NOT IN (
                    SELECT room_id
                    FROM bookings
                    WHERE booking_date = ?
                      AND is_cancelled = 0
                )
                ORDER BY name
                """,
                (booking_date,),
            ).fetchall()
    return render(
        request,
        "rooms/available.html",
        {"rooms": rooms, "booking_date": booking_date},
    )
