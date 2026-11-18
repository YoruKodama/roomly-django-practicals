from django import forms

from .models import Room


class AvailabilityForm(forms.Form):
    date = forms.DateField(label="Дата", widget=forms.DateInput(attrs={"type": "date"}))


class RoomImageForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = ["image"]

    def clean_image(self):
        value = self.cleaned_data.get("image")
        if value and value.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Размер изображения должен быть не больше 5 МБ.")
        return value
