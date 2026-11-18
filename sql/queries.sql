-- 1. Получение списка всех помещений.
SELECT id, name, capacity
FROM rooms
ORDER BY name;

-- 2. Поиск помещений по минимальной вместимости.
SELECT id, name, capacity
FROM rooms
WHERE capacity >= :min_capacity
ORDER BY capacity, name;

-- 3. Список активных бронирований.
SELECT id, room_id, user_id, booking_date
FROM bookings
WHERE is_cancelled = 0
ORDER BY booking_date, id;

-- 4. Бронирования на указанную дату.
SELECT id, room_id, user_id, booking_date
FROM bookings
WHERE booking_date = :booking_date
  AND is_cancelled = 0
ORDER BY id;

-- 5. Связанная информация о бронированиях.
SELECT
    bookings.id,
    bookings.booking_date,
    rooms.name AS room_name,
    users.name AS user_name,
    users.email
FROM bookings
JOIN rooms ON rooms.id = bookings.room_id
JOIN users ON users.id = bookings.user_id
WHERE bookings.is_cancelled = 0
ORDER BY bookings.booking_date, bookings.id;

-- 6. Количество бронирований по помещениям.
SELECT rooms.id, rooms.name, COUNT(bookings.id) AS booking_count
FROM rooms
LEFT JOIN bookings
    ON bookings.room_id = rooms.id
   AND bookings.is_cancelled = 0
GROUP BY rooms.id, rooms.name
ORDER BY booking_count DESC, rooms.name;

-- 7. Помещения с двумя и более активными бронированиями.
SELECT rooms.name, COUNT(bookings.id) AS booking_count
FROM rooms
JOIN bookings
    ON bookings.room_id = rooms.id
   AND bookings.is_cancelled = 0
GROUP BY rooms.id, rooms.name
HAVING COUNT(bookings.id) >= :minimum_bookings
ORDER BY booking_count DESC, rooms.name;

-- 8. Сводные показатели по вместимости помещений.
SELECT COUNT(*) AS room_count,
       MIN(capacity) AS minimum_capacity,
       MAX(capacity) AS maximum_capacity,
       AVG(capacity) AS average_capacity,
       SUM(capacity) AS total_capacity
FROM rooms;

-- 9. Самые вместительные помещения с пагинацией.
SELECT id, name, capacity
FROM rooms
ORDER BY capacity DESC, name
LIMIT :limit OFFSET :offset;

-- 10. Пользователи без активных бронирований.
SELECT users.id, users.name, users.email
FROM users
LEFT JOIN bookings
    ON bookings.user_id = users.id
   AND bookings.is_cancelled = 0
WHERE bookings.id IS NULL
ORDER BY users.name;

-- 11. Проверка отсутствующих описаний помещений.
SELECT id, name
FROM rooms
WHERE description IS NULL
ORDER BY name;
