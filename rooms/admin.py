from django.contrib import admin

from bookings.admin import BookingInline

from .models import Room


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ["name", "capacity", "room_type", "is_large"]
    list_filter = ["room_type", "is_large"]
    search_fields = ["name", "description"]
    ordering = ["name"]
    list_per_page = 20
    prepopulated_fields = {"slug": ["name"]}
    readonly_fields = ["is_large"]
    inlines = [BookingInline]
