"""Запускать через manage.py shell. Меняет и удаляет только свои тестовые записи."""

from datetime import timedelta
from uuid import uuid4

from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.urls import resolve, reverse
from django.utils import timezone

from bookings.models import Booking, User
from rooms.models import Room

print("1. Чтение существующих данных (без изменения):")
print("Room:", list(Room.objects.all().values("id", "name")[:3]))
print("User:", list(User.objects.all().values("id", "name")[:3]))
print("Booking:", list(Booking.objects.active().values("id", "room_id", "booking_date")[:3]))
before = (Room.objects.count(), User.objects.count(), Booking.objects.count())

with transaction.atomic():
    token = uuid4().hex[:12]
    room = Room(name="Тест защиты", capacity=10, slug=f"defense-{token}")
    room.full_clean()
    room.save()
    user = User.objects.create(name="Тестовый клиент защиты", email=f"defense-{token}@example.com")
    booking = Booking(
        room=room,
        user=user,
        booking_date=timezone.localdate() + timedelta(days=1),
        comment="Тест защиты",
    )
    booking.full_clean()
    booking.save()
    room_id, user_id, booking_id = room.pk, user.pk, booking.pk
    print("\n2. Созданы только тестовые Room, User и Booking:", room_id, user_id, booking_id)

    print("\n3. Именованные маршруты:")
    print("get_absolute_url():", room.get_absolute_url())
    print("reverse():", reverse("rooms:detail", kwargs={"slug": room.slug}))
    matched = resolve(room.get_absolute_url())
    print("Разрешение URL:", matched.view_name, matched.kwargs)

    print("\n4. Поле в памяти и в базе до save():")
    room.capacity = 25
    print("В памяти:", room.capacity)
    print("В базе:", Room.objects.get(pk=room_id).capacity)
    assert Room.objects.get(pk=room_id).capacity == 10
    room.save()
    reread = Room.objects.get(pk=room_id)
    print("В базе после save():", reread.capacity)
    assert reread.capacity == 25

    print("\n5. Изменение и повторное чтение бронирования:")
    booking.comment = "Комментарий изменён на защите"
    booking.save()
    print(Booking.objects.get(pk=booking_id).comment)

    print("\n6. Защита связей PROTECT:")
    try:
        room.delete()
    except ProtectedError:
        print("Удаление помещения запрещено: на него ссылается тестовое бронирование.")
    else:
        raise AssertionError("Ожидался ProtectedError")

    print("\n7. Удаление только созданных тестовых объектов:")
    print("Booking.delete():", booking.delete())
    assert not Booking.objects.filter(pk=booking_id).exists()
    print("User.delete():", user.delete())
    print("Room.delete():", room.delete())
    assert not Room.objects.filter(pk=room_id).exists()
    assert not User.objects.filter(pk=user_id).exists()

after = (Room.objects.count(), User.objects.count(), Booking.objects.count())
assert before == after, (before, after)
print("\nГотово. Количество исходных записей сохранено:", before, "->", after)
