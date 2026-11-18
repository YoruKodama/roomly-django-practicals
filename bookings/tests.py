from datetime import date, timedelta

from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from rooms.models import Room

from .models import Booking, User


class BookingFixture(TestCase):
    def setUp(self):
        self.room = Room.objects.create(name="Зал", capacity=20, slug="hall")
        self.user = User.objects.create(name="Анна", email="anna@example.com")
        self.booking = Booking.objects.create(
            room=self.room, user=self.user, booking_date=date(2027, 1, 1)
        )


class BookingTests(BookingFixture):
    def test_unique_active_constraint(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Booking.objects.create(
                room=self.room, user=self.user, booking_date=self.booking.booking_date
            )

    def test_protect_client(self):
        with self.assertRaises(ProtectedError):
            self.user.delete()

    def test_list_filter_and_pagination(self):
        for i in range(1, 8):
            Booking.objects.create(
                room=self.room,
                user=self.user,
                booking_date=date(2027, 1, 1) + timedelta(days=i),
            )
        response = self.client.get("/bookings/?q=Зал&sort=-booking_date")
        self.assertEqual(len(response.context["page_obj"]), 5)
        self.assertContains(response, "sort=-booking_date")
        self.assertEqual(response.context["page_obj"][0]["booking_date"], date(2027, 1, 8))
        self.assertEqual(self.client.get("/bookings/?q=нет").context["page_obj"].paginator.count, 0)

    def test_detail_joins_in_one_query(self):
        with self.assertNumQueries(1):
            b = Booking.objects.with_details().get(pk=self.booking.pk)
            self.assertEqual(b.room.name, "Зал")
            self.assertEqual(b.user.name, "Анна")
        self.assertEqual(self.client.get("/bookings/999/").status_code, 404)

    def test_statistics_includes_empty_room(self):
        Room.objects.create(name="Пустой", capacity=10, slug="empty")
        response = self.client.get("/bookings/statistics/")
        self.assertContains(response, "Пустой")
        self.assertEqual(response.context["totals"]["active"], 1)
        self.assertEqual(response.context["capacity"]["total"], 30)


class FormTests(BookingFixture):
    def payload(self, **changes):
        data = {
            "room": self.room.pk,
            "user": self.user.pk,
            "booking_date": "2027-02-01",
            "comment": "  Встреча  ",
        }
        data.update(changes)
        return data

    def test_create_and_edit(self):
        response = self.client.post("/bookings/create/", self.payload())
        self.assertEqual(response.status_code, 302)
        b = Booking.objects.get(booking_date="2027-02-01")
        self.assertEqual(b.comment, "Встреча")
        response = self.client.post(
            f"/bookings/{b.pk}/edit/", self.payload(booking_date="2027-02-02")
        )
        self.assertEqual(response.status_code, 302)
        b.refresh_from_db()
        self.assertEqual(b.booking_date, date(2027, 2, 2))

    def test_conflict_and_self_edit(self):
        data = self.payload(booking_date="2027-01-01")
        self.assertContains(self.client.post("/bookings/create/", data), "уже занято")
        self.assertEqual(
            self.client.post(f"/bookings/{self.booking.pk}/edit/", data).status_code,
            302,
        )
        self.assertEqual(Booking.objects.count(), 1)

    def test_invalid_input_not_saved(self):
        for changes in [
            {"booking_date": "wrong"},
            {"booking_date": "2020-01-01"},
            {"room": 9999},
            {"user": ""},
        ]:
            response = self.client.post("/bookings/create/", self.payload(**changes))
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context["form"].errors)
        self.assertEqual(Booking.objects.count(), 1)

    def test_cancel_post_only_changes_status(self):
        url = f"/bookings/{self.booking.pk}/cancel/"
        self.assertEqual(self.client.get(url).status_code, 200)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.ACTIVE)
        self.assertEqual(self.client.post(url).status_code, 302)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.CANCELLED)
        self.assertEqual(Booking.objects.count(), 1)
        self.assertEqual(
            self.client.post(
                "/bookings/create/", self.payload(booking_date="2027-01-01")
            ).status_code,
            302,
        )

    def test_status_cannot_be_forged(self):
        self.client.post("/bookings/create/", self.payload(status="completed"))
        self.assertEqual(
            Booking.objects.get(booking_date="2027-02-01").status, Booking.Status.ACTIVE
        )

    def test_csrf_required(self):
        from django.test import Client

        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post("/bookings/create/", self.payload()).status_code, 403)
        self.assertEqual(client.post(f"/bookings/{self.booking.pk}/cancel/").status_code, 403)

    def test_filter_invalid_period_and_id(self):
        for query in [
            "date=wrong",
            "room=999",
            "sort=SQL",
            "date_from=2027-02-02&date_to=2027-01-01",
        ]:
            response = self.client.get("/bookings/?" + query)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context["form"].errors)
            self.assertEqual(response.context["page_obj"].paginator.count, 0)

    def test_database_failure_shows_error(self):
        from unittest.mock import patch

        from django.db import DatabaseError, IntegrityError

        for error, message in [
            (IntegrityError("conflict"), "уже занято"),
            (DatabaseError("offline"), "Повторите попытку"),
        ]:
            with (
                patch("bookings.forms.BookingForm.save", side_effect=error),
                patch("bookings.views.logging.getLogger"),
            ):
                self.assertContains(self.client.post("/bookings/create/", self.payload()), message)
        self.assertEqual(Booking.objects.count(), 1)


class AdminAndImportTests(TestCase):
    def test_import_preserves_ids_and_refuses_overwrite(self):
        from io import StringIO

        from django.core.management import call_command
        from django.core.management.base import CommandError

        call_command("import_pr7", "--json", stdout=StringIO())
        self.assertEqual(Room.objects.count(), 4)
        self.assertEqual(User.objects.count(), 3)
        self.assertEqual(Booking.objects.count(), 4)
        self.assertEqual(Booking.objects.get(pk=3).status, Booking.Status.CANCELLED)
        with self.assertRaises(CommandError):
            call_command("import_pr7", "--json")

    def test_admin_pages_and_computed_field(self):
        from django.contrib.auth import get_user_model

        account = get_user_model().objects.create_superuser(
            "tester", "tester@example.com", "test-only-password"
        )
        self.client.force_login(account)
        room = Room.objects.create(name="Большой зал", slug="large", capacity=60)
        self.assertTrue(Room.objects.get(pk=room.pk).is_large)
        room.capacity = 20
        room.save()
        self.assertFalse(Room.objects.get(pk=room.pk).is_large)
        for url in [
            "/admin/",
            "/admin/rooms/room/",
            "/admin/bookings/user/",
            "/admin/bookings/booking/",
            f"/admin/rooms/room/{room.pk}/change/",
        ]:
            self.assertEqual(self.client.get(url).status_code, 200)
