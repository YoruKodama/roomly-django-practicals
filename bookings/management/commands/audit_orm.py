import json

from django.core.management.base import BaseCommand
from django.db import connection
from django.db.models import Count, F, Q
from django.test.utils import CaptureQueriesContext

from bookings.models import Booking
from rooms.models import Room


class Command(BaseCommand):
    help = "Зафиксировать фактические ORM/SQL-запросы для защиты практических"

    def handle(self, *args, **options):
        with CaptureQueriesContext(connection) as captured:
            rows = list(
                Booking.objects.active()
                .annotate(room_name=F("room__name"), user_name=F("user__name"))
                .values("pk", "room_name", "user_name")
            )
            groups = list(
                Room.objects.annotate(
                    total=Count("bookings", filter=Q(bookings__status=Booking.Status.ACTIVE))
                ).values("name", "total")
            )
            b = Booking.objects.with_details().first()
            detail = {"room": b.room.name, "user": b.user.name} if b else None
        self.stdout.write(
            json.dumps(
                {
                    "rows": rows,
                    "groups": groups,
                    "detail": detail,
                    "query_count": len(captured),
                    "sql": [q["sql"] for q in captured],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
