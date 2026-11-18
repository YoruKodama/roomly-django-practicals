import sqlite3
import unittest

from db.database import get_connection, initialize_database
from db.import_json import main as import_json


class DatabaseTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        initialize_database()
        import_json()

    def test_expected_tables_and_foreign_keys_exist(self):
        with get_connection() as connection:
            tables = {
                row["name"]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                )
            }
            self.assertTrue({"rooms", "users", "bookings"}.issubset(tables))
            foreign_keys = connection.execute(
                "PRAGMA foreign_key_list(bookings)"
            ).fetchall()
            self.assertEqual({row["table"] for row in foreign_keys}, {"rooms", "users"})

    def test_json_data_is_imported(self):
        with get_connection() as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM rooms").fetchone()[0], 4)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM users").fetchone()[0], 3)
            self.assertEqual(
                connection.execute(
                    "SELECT COUNT(*) FROM bookings WHERE is_cancelled = 0"
                ).fetchone()[0],
                3,
            )

    def test_foreign_keys_are_enforced(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with get_connection() as connection:
                connection.execute(
                    """
                    INSERT INTO bookings (room_id, user_id, booking_date)
                    VALUES (999, 1, '2026-10-01')
                    """
                )

    def test_parameterized_capacity_query(self):
        with get_connection() as connection:
            rooms = connection.execute(
                """
                SELECT name, capacity FROM rooms
                WHERE capacity >= ?
                ORDER BY capacity
                """,
                (30,),
            ).fetchall()
            self.assertEqual([row["name"] for row in rooms], ["Аудитория 301", "Конференц-зал"])


if __name__ == "__main__":
    unittest.main()
