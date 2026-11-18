from django.shortcuts import render

from db.database import get_connection


def booking_list(request):
    with get_connection() as connection:
        bookings = connection.execute(
            """
            SELECT bookings.id, bookings.booking_date,
                   rooms.name AS room_name, rooms.capacity,
                   users.name AS user_name
            FROM bookings
            JOIN rooms ON rooms.id = bookings.room_id
            JOIN users ON users.id = bookings.user_id
            WHERE bookings.is_cancelled = 0
            ORDER BY bookings.booking_date, bookings.id
            """
        ).fetchall()
    return render(request, "bookings/booking_list.html", {"bookings": bookings})


def statistics(request):
    with get_connection() as connection:
        statistics_data = connection.execute(
            """
            SELECT rooms.name AS room_name,
                   COUNT(bookings.id) AS bookings_count
            FROM rooms
            LEFT JOIN bookings
                ON rooms.id = bookings.room_id
               AND bookings.is_cancelled = 0
            GROUP BY rooms.id, rooms.name
            ORDER BY bookings_count DESC, rooms.name
            """
        ).fetchall()
    return render(
        request,
        "bookings/statistics.html",
        {"statistics": statistics_data},
    )
