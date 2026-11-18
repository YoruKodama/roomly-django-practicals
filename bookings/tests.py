from datetime import date, timedelta
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from rooms.models import Room
from .models import Booking, User


class BookingTests(TestCase):
    def setUp(self):
        self.room = Room.objects.create(name='Зал', capacity=20, slug='hall')
        self.user = User.objects.create(name='Анна', email='anna@example.com')
        self.booking = Booking.objects.create(room=self.room, user=self.user, booking_date=date(2027, 1, 1))

    def test_unique_active_constraint(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Booking.objects.create(room=self.room, user=self.user, booking_date=self.booking.booking_date)

    def test_protect_client(self):
        with self.assertRaises(ProtectedError):
            self.user.delete()

    def test_list_filter_and_pagination(self):
        for i in range(1, 8):
            Booking.objects.create(room=self.room, user=self.user, booking_date=date(2027, 1, 1) + timedelta(days=i))
        response = self.client.get('/bookings/?q=Зал&sort=-booking_date')
        self.assertEqual(len(response.context['page_obj']), 5)
        self.assertContains(response, 'sort=-booking_date')
        self.assertEqual(response.context['page_obj'][0]['booking_date'], date(2027, 1, 8))
        self.assertEqual(self.client.get('/bookings/?q=нет').context['page_obj'].paginator.count, 0)

    def test_detail_joins_in_one_query(self):
        with self.assertNumQueries(1):
            b = Booking.objects.with_details().get(pk=self.booking.pk)
            self.assertEqual(b.room.name, 'Зал')
            self.assertEqual(b.user.name, 'Анна')
        self.assertEqual(self.client.get('/bookings/999/').status_code, 404)

    def test_statistics_includes_empty_room(self):
        Room.objects.create(name='Пустой', capacity=10, slug='empty')
        response = self.client.get('/bookings/statistics/')
        self.assertContains(response, 'Пустой')
        self.assertEqual(response.context['totals']['active'], 1)
        self.assertEqual(response.context['capacity']['total'], 30)
