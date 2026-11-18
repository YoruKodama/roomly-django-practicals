from django.contrib import admin

from .models import Booking, User


class BookingInline(admin.TabularInline):
    model = Booking
    extra = 0
    show_change_link = True


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ["name", "email"]
    search_fields = ["name", "email"]
    ordering = ["name"]
    inlines = [BookingInline]


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ["id", "room", "user", "booking_date", "status"]
    list_filter = ["status", "booking_date", "room"]
    search_fields = ["room__name", "user__name", "user__email"]
    ordering = ["-booking_date", "id"]
    list_per_page = 20
    list_select_related = ["room", "user"]
    autocomplete_fields = ["room", "user"]
    date_hierarchy = "booking_date"


admin.site.site_header = "Roomly — управление бронированиями"
admin.site.site_title = "Roomly Admin"
admin.site.index_title = "Управление данными"
