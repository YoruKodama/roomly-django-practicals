from datetime import date

from django.test import TestCase

from bookings.models import Booking, User

from .models import Room


class RoomTests(TestCase):
    def setUp(self):
        self.room = Room.objects.create(name="Зал", capacity=20, slug="hall")
        self.user = User.objects.create(name="Анна", email="anna@example.com")

    def test_available_only_active_blocks(self):
        b = Booking.objects.create(room=self.room, user=self.user, booking_date=date(2027, 1, 1))
        self.assertNotContains(self.client.get("/rooms/available/?date=2027-01-01"), "hall/")
        for status in [Booking.Status.CANCELLED, Booking.Status.COMPLETED]:
            b.status = status
            b.save()
            self.assertContains(self.client.get("/rooms/available/?date=2027-01-01"), "hall/")

    def test_detail_and_missing(self):
        self.assertContains(self.client.get(self.room.get_absolute_url()), "Зал")
        self.assertEqual(self.client.get("/rooms/missing/").status_code, 404)

    def test_bad_date(self):
        self.assertContains(
            self.client.get("/rooms/available/?date=oops"), "Введите правильную дату"
        )

    def test_image_upload_and_invalid_file(self):
        import io
        import tempfile

        from django.contrib.auth import get_user_model
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.test import override_settings
        from PIL import Image

        url = "/rooms/hall/image/"
        self.assertEqual(self.client.get(url).status_code, 302)
        account = get_user_model().objects.create_superuser(
            "image-admin", "image@example.com", "test-only-password"
        )
        self.client.force_login(account)
        with (
            tempfile.TemporaryDirectory() as directory,
            override_settings(MEDIA_ROOT=directory),
        ):
            invalid = SimpleUploadedFile("bad.png", b"not-image", content_type="image/png")
            self.assertTrue(self.client.post(url, {"image": invalid}).context["form"].errors)
            data = io.BytesIO()
            Image.new("RGB", (32, 32), "blue").save(data, format="PNG")
            image = SimpleUploadedFile("room.png", data.getvalue(), content_type="image/png")
            self.assertEqual(self.client.post(url, {"image": image}).status_code, 302)
            self.room.refresh_from_db()
            self.assertTrue(self.room.image.storage.exists(self.room.image.name))
            self.assertContains(self.client.get(self.room.get_absolute_url()), self.room.image.url)
