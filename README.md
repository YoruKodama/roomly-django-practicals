# Roomly: SQLite data layer

Учебная реализация практической работы №7: данные Roomly хранятся в SQLite,
а JSON-файлы используются как исходные данные для импорта.

## Django-страницы

Проект содержит четыре пользовательских сценария, получающих данные SQL-запросами
из SQLite:

- `/rooms/` — список помещений;
- `/bookings/` — активные бронирования с `JOIN`;
- `/rooms/available/?date=YYYY-MM-DD` — поиск свободных помещений;
- `/bookings/statistics/` — статистика с `LEFT JOIN`, `COUNT` и `GROUP BY`.

### Приложения

Django-проект разделён на независимые приложения:

- `rooms` — список помещений и поиск свободных помещений;
- `bookings` — список бронирований и статистика.

Оба приложения зарегистрированы в `roomly/settings.py` через конфигурационные
классы `rooms.apps.RoomsConfig` и `bookings.apps.BookingsConfig`. Такой способ
регистрации явно связывает приложение с его настройками из `apps.py` и
соответствует рекомендуемому Django подходу.

## Запуск

Из корня проекта:

```powershell
py -m db.database
py -m db.import_json
py manage.py check
py manage.py runserver
py -m unittest discover -s tests -v
```

`db.import_json` можно запускать повторно: импорт выполняется в одной
транзакции и заменяет предыдущие данные. Схема находится в `sql/schema.sql`,
проверенные запросы — в `sql/queries.sql`, база создаётся в `data/roomly.sqlite`.
