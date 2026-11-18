from rooms.models import Room


def site_info(request):
    return {"site_name": "Roomly", "room_count": Room.objects.count()}
