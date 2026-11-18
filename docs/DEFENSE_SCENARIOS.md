# Четыре сценария защиты из скриншотов

Все команды выполняются из `C:\Django_Practicals`. Команды терминала вводятся в PowerShell, Python-команды — после запуска Django Shell, где отображается `>>>`. Символы `>>>` вводить не нужно.

## 1. Маршрут карточки помещения и формирование ссылки

Открыть в редакторе:

- `rooms/urls.py`: `app_name = "rooms"` и `path("<slug:slug>/", views.room_detail, name="detail")`.
- `rooms/models.py`: метод `Room.get_absolute_url()`.
- `rooms/templates/rooms/room_list.html`: ссылка `<a href="{{ room.get_absolute_url }}">`.
- `rooms/views.py`: `room_detail(request, slug)` и поиск `get_object_or_404(Room, slug=slug)`.

Сказать:

> Пространство имён rooms и имя detail образуют имя маршрута rooms:detail. Метод get_absolute_url вызывает reverse и передаёт slug помещения. Django подставляет его в маршрут и получает адрес карточки. Представление принимает этот же аргумент slug и по нему ищет помещение.

В браузере открыть `http://127.0.0.1:8000/rooms/`, нажать название помещения, затем ссылку «Помещения» в верхней навигации. Показать, что адрес карточки содержит slug, а возврат ведёт к списку.

В Shell можно подтвердить:

```python
from django.urls import reverse, resolve
from rooms.models import Room
r = Room.objects.first()
r.get_absolute_url()
reverse('rooms:detail', kwargs={'slug': r.slug})
resolve(r.get_absolute_url()).view_name
```

Что ответить про изменение кода:

- Если переименовать `name="detail"`, нужно согласованно изменить `reverse("rooms:detail", ...)` и все `{% url 'rooms:detail' ... %}`. Иначе при построении ссылки возникнет `NoReverseMatch`.
- Если поменять `<slug:slug>` на `<slug:room_slug>`, нужно изменить ключ в `kwargs` и аргумент функции представления. Иначе возникнет ошибка построения ссылки либо несовпадение аргументов view.
- Если меняется только текст пути, а имя маршрута и аргументы сохраняются, reverse сформирует новый URL автоматически.
- `slug` — человекочитаемая уникальная часть адреса. В модели он объявлен с `unique=True`.

Не требуется специально ломать рабочие маршруты: достаточно показать согласованные участки и объяснить последствия.

## 2. Обработка ошибки запроса/сохранения в БД

Открыть `bookings/views.py`, функцию `booking_edit()`:

```python
try:
    with transaction.atomic():
        saved = form.save()
except IntegrityError:
    form.add_error(None, 'Помещение уже занято. Обновите данные и выберите другую дату.')
except DatabaseError:
    logging.getLogger(__name__).exception('Не удалось сохранить бронирование')
    form.add_error(None, 'Не удалось сохранить данные. Повторите попытку позже.')
```

Сказать:

> form.save выполняет INSERT или UPDATE через ORM. Операция находится в транзакции: при исключении изменения откатываются. IntegrityError обрабатывается отдельно от общего DatabaseError. Пользователь снова видит форму с сообщением об ошибке; подробности неожиданной ошибки сохраняются в журнале. Исключение ловится после выхода из atomic, когда транзакция уже откатилась.

Открыть `bookings/tests.py`, тест `FormTests.test_database_failure_shows_error`. Запустить в PowerShell:

```powershell
.\.venv\Scripts\python.exe manage.py test bookings.tests.FormTests.test_database_failure_shows_error -v 2
```

Сказать:

> Тест через mock временно подменяет BookingForm.save и вызывает IntegrityError, затем DatabaseError. Он отправляет POST и проверяет, что страница содержит ожидаемое сообщение, а новая запись не появляется. Проверка использует отдельную тестовую БД; рабочую базу намеренно не повреждаем.

`IntegrityError` — подкласс `DatabaseError`, поэтому более конкретный обработчик стоит первым. В этом view любое IntegrityError при сохранении отображается как конфликт бронирования; остальные типы ошибок БД получают общее сообщение. Это обработка конкретного сценария сохранения, а не всех ошибок приложения.

Обычное повторное бронирование в браузере в большинстве случаев останавливает валидация до save. Оно демонстрирует бизнес-правило, но не заменяет тест веток исключений БД.

## 3. Чтение и изменение поля, память и база данных

Запустить в PowerShell:

```powershell
cd C:\Django_Practicals
.\.venv\Scripts\python.exe manage.py shell
```

В Shell вводить по одной команде:

```python
from rooms.models import Room
from bookings.models import User, Booking
from uuid import uuid4

list(Room.objects.all()[:3])
list(User.objects.all()[:3])
list(Booking.objects.filter(status=Booking.Status.ACTIVE)[:3])

r = Room(name='Тест защиты', capacity=10, slug='defense-' + uuid4().hex)
r.full_clean()
r.save()
room_id = r.pk

r.capacity
r.capacity = 25
r.capacity
Room.objects.get(pk=room_id).capacity

r.save()
Room.objects.get(pk=room_id).capacity
```

Ожидаемый результат: до save в памяти 25, в базе 10; после save повторное чтение из базы даёт 25.

Сказать:

> Присваивание меняет атрибут объекта Python в оперативной памяти. Оно само не отправляет UPDATE. save сохраняет изменение в БД. Новый get читает сохранённую запись. refresh_from_db позволяет обновить уже существующий объект данными из базы. full_clean запускает проверки модели; обычный save автоматически её не вызывает.

## 4. Создание, изменение и удаление специально созданной записи

Продолжить в том же Shell, используя тестовое помещение r из предыдущего пункта:

```python
from datetime import timedelta
from django.utils import timezone
from django.db.models.deletion import ProtectedError

u = User.objects.create(name='Тестовый клиент', email='defense-' + uuid4().hex + '@example.com')
b = Booking(room=r, user=u, booking_date=timezone.localdate() + timedelta(days=1))
b.full_clean()
b.save()
booking_id = b.pk

b.comment = 'Изменено на защите'
b.save()
Booking.objects.get(pk=booking_id).comment
```

По желанию показать запрет удаления связанного помещения. Для многострочного try после except-блока нажать Enter на пустой строке:

```python
try:
    r.delete()
except ProtectedError:
    print('Удаление запрещено: есть связанное бронирование')

```

Удалить только свои тестовые объекты в порядке от зависимого к родительским:

```python
b.delete()
Booking.objects.filter(pk=booking_id).exists()
u.delete()
r.delete()
Room.objects.filter(pk=room_id).exists()
```

Обе проверки exists должны вернуть False.

Сказать:

> Создание новой модели и save приводят к INSERT; изменение сохранённого объекта и save — к UPDATE; delete удаляет запись. ORM формирует SQL и выполняет необходимые проверки связей. PROTECT запрещает удаление помещения и клиента, пока есть связанные бронирования. При CASCADE зависимые записи удалялись бы вместе с родителем. Для отмены настоящего бронирования в приложении используется смена статуса, а не удаление.

Удаление в Django может выполнять дополнительные запросы для обработки связей. Не нужно утверждать, что любой вызов ORM всегда равен ровно одному SQL-запросу.

## Автоматическая проверка тех же операций

Для репетиции, после выхода из интерактивной Shell командой `exit()`:

```powershell
.\.venv\Scripts\python.exe manage.py shell -c "exec(open('tools/defense_demo.py', encoding='utf-8').read())"
```

Скрипт читает исходные записи, создаёт отдельные тестовые Room, User и Booking, показывает память/save, разрешение URL и PROTECT, затем удаляет свои записи. Проверки встроены в скрипт. На защите, если попросят вводить команды вручную, используй шаги 3–4, а не заменяй демонстрацию одним запуском скрипта.
