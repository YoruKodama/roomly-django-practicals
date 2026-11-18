"""Скриншоты настоящего приложения на отдельной копии локальной базы."""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
demo = ROOT / 'backups' / 'browser-demo.sqlite3'
demo.parent.mkdir(exist_ok=True)
shutil.copy2(ROOT / 'db.sqlite3', demo)
os.environ['DJANGO_SETTINGS_MODULE'] = 'roomly.settings'
os.environ['ROOMLY_DB_PATH'] = str(demo)
os.environ['ENABLE_DEBUG_TOOLBAR'] = '1'

import django

django.setup()
from bookings.models import Booking, User
from rooms.models import Room
from playwright.sync_api import sync_playwright

room = Room.objects.first()
user = User.objects.first()
for day in range(1, 10):
    Booking.objects.get_or_create(room=room, booking_date=f'2027-01-{day:02}', defaults={'user': user, 'comment': 'Демонстрационные данные для проверки пагинации'})

out = ROOT / 'docs' / 'evidence'
out.mkdir(exist_ok=True)
server_log = open(ROOT / 'backups' / 'browser-server.log', 'w', encoding='utf-8')
server = subprocess.Popen([sys.executable, 'manage.py', 'runserver', '127.0.0.1:8001', '--noreload'], env=os.environ.copy(), stdout=server_log, stderr=server_log, creationflags=subprocess.CREATE_NO_WINDOW)
results = []
try:
    for _ in range(100):
        try:
            urllib.request.urlopen('http://127.0.0.1:8001/rooms/', timeout=1)
            break
        except OSError:
            time.sleep(.1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=str(Path.home() / 'AppData/Local/ms-playwright/chromium-1248/chrome-win64/chrome.exe'))
        page = browser.new_page(viewport={'width': 1440, 'height': 1080}, locale='ru-RU')

        def capture(path, name):
            response = page.goto('http://127.0.0.1:8001' + path)
            page.wait_for_load_state('networkidle')
            assert response.status == 200, (path, response.status)
            if page.locator('#djHideToolBarButton').is_visible():
                page.locator('#djHideToolBarButton').click()
            page.screenshot(path=str(out / (name + '.png')), full_page=True)
            results.append({'url': path, 'status': response.status, 'screenshot': name + '.png'})

        capture('/rooms/', '01-rooms')
        capture('/bookings/?status=active&sort=-booking_date&page=2', '02-filter-pagination')
        capture('/bookings/statistics/', '03-statistics')
        capture('/bookings/create/', '04-create-form')
        page.locator('#id_room').select_option(str(room.pk))
        page.locator('#id_user').select_option(str(user.pk))
        page.locator('#id_booking_date').fill('2027-01-01')
        page.get_by_role('button', name='Сохранить', exact=True).click()
        page.get_by_text('Помещение уже занято на выбранную дату.', exact=True).first.wait_for()
        page.screenshot(path=str(out / '05-conflict-validation.png'), full_page=True)
        page.locator('#id_booking_date').fill('2027-02-01')
        page.locator('#id_comment').fill('Создано через браузер для проверки формы')
        page.get_by_role('button', name='Сохранить', exact=True).click()
        page.wait_for_url('**/bookings/*/')
        assert page.get_by_text('Бронирование сохранено.', exact=True).count()
        page.get_by_role('link', name='Изменить', exact=True).click()
        page.locator('#id_comment').fill('Изменено через браузер')
        page.get_by_role('button', name='Сохранить', exact=True).click()
        page.get_by_role('link', name='Отменить', exact=True).click()
        page.get_by_role('button', name='Подтвердить отмену', exact=True).click()
        page.get_by_text('Отменено', exact=True).wait_for()
        page.screenshot(path=str(out / '06-cancelled-booking.png'), full_page=True)
        results.append({'scenario': 'create -> edit -> cancel via browser', 'result': 'passed'})

        page.goto('http://127.0.0.1:8001/admin/login/')
        secret = (ROOT / 'LOCAL_ACCESS.txt').read_text(encoding='utf-8').split('Password: ')[1].strip()
        page.locator('#id_username').fill('admin')
        page.locator('#id_password').fill(secret)
        page.get_by_role('button', name='Войти', exact=True).click()
        page.wait_for_url('**/admin/')
        capture('/admin/bookings/booking/?status__exact=active', '07-admin-bookings')
        capture(f'/admin/rooms/room/{room.pk}/change/', '08-admin-inline')
        capture('/bookings/?status=active&sort=booking_date', '09-debug-toolbar')
        # SQL panel is loaded by the real Debug Toolbar, not drawn into a mockup.
        if page.locator('#djShowToolBarButton').is_visible():
            page.locator('#djShowToolBarButton').click()
        page.locator('#djdt-SQLPanel a').first.click()
        page.locator('#SQLPanel').wait_for(state='visible')
        page.screenshot(path=str(out / '10-debug-sql-panel.png'), full_page=True)
        results.append({'scenario': 'Django Debug Toolbar SQL panel', 'result': 'visible'})
        page.locator('#SQLPanel .djDebugClose').click()
        page.locator('#djHideToolBarButton').click()
        page.set_viewport_size({'width': 390, 'height': 844})
        capture('/rooms/', '11-mobile-rooms')
        browser.close()
    (out / 'browser_checks.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Browser checks passed; screenshots saved to docs/evidence')
finally:
    server.terminate()
    server.wait(timeout=15)
    server_log.close()
