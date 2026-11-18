from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse


class User(models.Model):
    """Клиент бронирования; учётные записи админки хранятся в auth.User."""

    name = models.CharField("Имя", max_length=150)
    email = models.EmailField("Электронная почта", unique=True)

    class Meta:
        ordering = ["name", "pk"]
        verbose_name = "клиент"
        verbose_name_plural = "Клиенты"

    def __str__(self):
        return self.name


class BookingQuerySet(models.QuerySet):
    def active(self):
        return self.filter(status=Booking.Status.ACTIVE)

    def with_details(self):
        return self.select_related("room", "user")


class Booking(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Активно"
        CANCELLED = "cancelled", "Отменено"
        COMPLETED = "completed", "Завершено"

    room = models.ForeignKey(
        "rooms.Room",
        on_delete=models.PROTECT,
        related_name="bookings",
        verbose_name="Помещение",
    )
    user = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="bookings", verbose_name="Клиент"
    )
    booking_date = models.DateField("Дата бронирования", db_index=True)
    status = models.CharField(
        "Статус", max_length=12, choices=Status.choices, default=Status.ACTIVE
    )
    comment = models.TextField("Комментарий", blank=True)
    objects = BookingQuerySet.as_manager()

    class Meta:
        ordering = ["booking_date", "pk"]
        verbose_name = "бронирование"
        verbose_name_plural = "Бронирования"
        constraints = [
            models.UniqueConstraint(
                fields=["room", "booking_date"],
                condition=models.Q(status="active"),
                name="unique_active_room_date",
                violation_error_message="Помещение уже занято на выбранную дату.",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["active", "cancelled", "completed"]),
                name="valid_booking_status",
            ),
        ]

    def clean(self):
        super().clean()
        if self.status == self.Status.ACTIVE and self.room_id and self.booking_date:
            conflicts = (
                type(self)
                .objects.active()
                .filter(room_id=self.room_id, booking_date=self.booking_date)
                .exclude(pk=self.pk)
            )
            if conflicts.exists():
                raise ValidationError({"booking_date": "Помещение уже занято на выбранную дату."})

    def __str__(self):
        return f"№{self.pk}: {self.room} — {self.booking_date}"

    def get_absolute_url(self):
        return reverse("bookings:detail", kwargs={"pk": self.pk})
