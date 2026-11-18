from datetime import date
from django.test import TestCase
from bookings.models import Booking, User
from .models import Room


class RoomTests(TestCase):
    def setUp(self):
        self.room = Room.objects.create(name='Зал', capacity=20, slug='hall')
        self.user = User.objects.create(name='Анна', email='anna@example.com')

    def test_available_only_active_blocks(self):
        b = Booking.objects.create(room=self.room, user=self.user, booking_date=date(2027, 1, 1))
        self.assertNotContains(self.client.get('/rooms/available/?date=2027-01-01'), 'hall/')
        for status in [Booking.Status.CANCELLED, Booking.Status.COMPLETED]:
            b.status = status
            b.save()
            self.assertContains(self.client.get('/rooms/available/?date=2027-01-01'), 'hall/')

    def test_detail_and_missing(self):
        self.assertContains(self.client.get(self.room.get_absolute_url()), 'Зал')
        self.assertEqual(self.client.get('/rooms/missing/').status_code, 404)

    def test_bad_date(self):
        self.assertContains(self.client.get('/rooms/available/?date=oops'), 'Введите правильную дату')
