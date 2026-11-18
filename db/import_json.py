from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from db.database import get_connection


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"


def load_json(filename: str) -> list[dict[str, Any]]:
    with (DATA_DIR / filename).open(encoding="utf-8") as file:
        records = json.load(file)
    if not isinstance(records, list) or not all(isinstance(item, dict) for item in records):
        raise ValueError(f"{filename} must contain a JSON array of objects")
    return records


def _require_fields(record: dict[str, Any], fields: Iterable[str], filename: str) -> None:
    missing = [field for field in fields if field not in record]
    if missing:
        raise ValueError(f"{filename} record is missing fields: {', '.join(missing)}")


def import_rooms(connection) -> None:
    rooms = load_json("rooms.json")
    for room in rooms:
        _require_fields(room, ("id", "name", "capacity"), "rooms.json")
    connection.executemany(
        """
        INSERT INTO rooms (id, name, capacity, room_type, description)
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            (
                room["id"],
                room["name"],
                room["capacity"],
                room.get("room_type"),
                room.get("description"),
            )
            for room in rooms
        ],
    )


def import_users(connection) -> None:
    users = load_json("users.json")
    for user in users:
        _require_fields(user, ("id", "name", "email"), "users.json")
    connection.executemany(
        "INSERT INTO users (id, name, email) VALUES (?, ?, ?)",
        [(user["id"], user["name"], user["email"]) for user in users],
    )


def import_bookings(connection) -> None:
    bookings = load_json("bookings.json")
    for booking in bookings:
        _require_fields(
            booking,
            ("id", "room_id", "user_id", "booking_date", "is_cancelled"),
            "bookings.json",
        )
    connection.executemany(
        """
        INSERT INTO bookings (
            id, room_id, user_id, booking_date, is_cancelled
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            (
                booking["id"],
                booking["room_id"],
                booking["user_id"],
                booking["booking_date"],
                int(booking["is_cancelled"]),
            )
            for booking in bookings
        ],
    )


def main() -> None:
    with get_connection() as connection:
        connection.execute("DELETE FROM bookings")
        connection.execute("DELETE FROM rooms")
        connection.execute("DELETE FROM users")
        import_rooms(connection)
        import_users(connection)
        import_bookings(connection)


if __name__ == "__main__":
    main()
