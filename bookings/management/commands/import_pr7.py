"""Перенос в новую БД: исходная SQLite открывается исключительно для чтения."""

import json
import sqlite3
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

from bookings.models import Booking, User
from rooms.models import Room


class Command(BaseCommand):
    help = "Атомарный импорт ПР7 из SQLite или исходных JSON с сохранением id и связей"

    def add_arguments(self, parser):
        parser.add_argument(
            "--source", type=Path, default=settings.BASE_DIR / "data" / "roomly.sqlite"
        )
        parser.add_argument("--json", action="store_true", help="Использовать data/*.json")

    @transaction.atomic
    def handle(self, *args, **options):
        if Room.objects.exists() or User.objects.exists() or Booking.objects.exists():
            raise CommandError("Целевая БД не пуста. Импорт не перезаписывает рабочие данные.")
        if options["json"]:
            data = {
                name: json.loads(
                    (settings.BASE_DIR / "data" / f"{name}.json").read_text(encoding="utf-8")
                )
                for name in ["rooms", "users", "bookings"]
            }
        else:
            source = options["source"].resolve()
            if not source.is_file():
                raise CommandError("Нет исходной БД. Укажите --source или --json.")
            with sqlite3.connect(source.as_uri() + "?mode=ro", uri=True) as connection:
                connection.row_factory = sqlite3.Row
                data = {
                    name: [dict(row) for row in connection.execute(f"SELECT * FROM {name}")]
                    for name in ["rooms", "users", "bookings"]
                }
        for row in data["rooms"]:
            room = Room(
                id=row["id"],
                name=row["name"],
                capacity=row["capacity"],
                room_type=row.get("room_type") or "",
                description=row.get("description") or "",
                slug=f"{slugify(row['name']) or 'room'}-{row['id']}",
            )
            room.full_clean()
            room.save()
        for row in data["users"]:
            user = User(**row)
            user.full_clean()
            user.save()
        for row in data["bookings"]:
            booking = Booking(
                id=row["id"],
                room_id=row["room_id"],
                user_id=row["user_id"],
                booking_date=row["booking_date"],
                status=Booking.Status.CANCELLED if row["is_cancelled"] else Booking.Status.ACTIVE,
            )
            booking.full_clean()
            booking.save()
        self.stdout.write(
            self.style.SUCCESS(
                "Перенесено: " + ", ".join(f"{name}={len(rows)}" for name, rows in data.items())
            )
        )
