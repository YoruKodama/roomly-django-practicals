from django import forms
from django.utils import timezone

from rooms.models import Room

from .models import Booking, User


class BookingFilterForm(forms.Form):
    q = forms.CharField(label="Поиск по помещению или клиенту", required=False, max_length=150)
    room = forms.ModelChoiceField(label="Помещение", queryset=Room.objects.all(), required=False)
    user = forms.ModelChoiceField(label="Клиент", queryset=User.objects.all(), required=False)
    date = forms.DateField(
        label="Точная дата",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    date_from = forms.DateField(
        label="С даты", required=False, widget=forms.DateInput(attrs={"type": "date"})
    )
    date_to = forms.DateField(
        label="По дату", required=False, widget=forms.DateInput(attrs={"type": "date"})
    )
    status = forms.ChoiceField(
        label="Статус",
        required=False,
        choices=[("", "Все статусы")] + list(Booking.Status.choices),
    )
    sort = forms.ChoiceField(
        label="Сортировка",
        required=False,
        choices=[
            ("booking_date", "По дате"),
            ("-booking_date", "Сначала новые"),
            ("room__name", "По помещению"),
            ("user__name", "По клиенту"),
        ],
    )

    def clean(self):
        data = super().clean()
        if data.get("date_from") and data.get("date_to") and data["date_from"] > data["date_to"]:
            raise forms.ValidationError("Начало периода должно быть не позже окончания.")
        return data


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ["room", "user", "booking_date", "comment"]
        widgets = {
            "booking_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "comment": forms.Textarea(attrs={"rows": 3, "placeholder": "Цель бронирования"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.original_date = self.instance.booking_date
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"

    def clean_booking_date(self):
        value = self.cleaned_data["booking_date"]
        if value < timezone.localdate() and value != self.original_date:
            raise forms.ValidationError(
                "Нельзя создавать или переносить бронирование на прошедшую дату."
            )
        return value

    def clean_comment(self):
        return self.cleaned_data["comment"].strip()
