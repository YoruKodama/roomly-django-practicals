import os
import unittest

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "roomly.settings")

import django

django.setup()

from django.test import Client, SimpleTestCase


class RoomlyPagesTestCase(SimpleTestCase):
    def setUp(self):
        self.client = Client()

    def test_room_list_uses_database(self):
        response = self.client.get("/rooms/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Аудитория 301")

    def test_booking_list_shows_joined_data(self):
        response = self.client.get("/bookings/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Анна Смирнова")
        self.assertContains(response, "Конференц-зал")
        self.assertNotContains(response, "2026-09-22")

    def test_available_rooms_uses_parameterized_date(self):
        response = self.client.get("/rooms/available/?date=2026-09-20")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Компьютерный класс")
        self.assertNotContains(response, "Аудитория 301")

    def test_statistics_includes_rooms_without_active_bookings(self):
        response = self.client.get("/bookings/statistics/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Переговорная")
        self.assertContains(response, "Количество бронирований: 0")


if __name__ == "__main__":
    unittest.main()
