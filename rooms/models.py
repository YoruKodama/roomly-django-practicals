from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse


class Room(models.Model):
    name = models.CharField("Название", max_length=150)
    capacity = models.PositiveIntegerField("Вместимость", validators=[MinValueValidator(1)])
    room_type = models.CharField("Тип помещения", max_length=100, blank=True)
    description = models.TextField("Описание", blank=True)
    slug = models.SlugField("Адрес", unique=True, max_length=180)

    is_large = models.GeneratedField(
        expression=models.Case(
            models.When(capacity__gte=50, then=True),
            default=False,
            output_field=models.BooleanField(),
        ),
        output_field=models.BooleanField(),
        db_persist=True,
        verbose_name="Большое помещение",
    )

    image = models.ImageField("Изображение", upload_to="rooms/%Y/%m/", blank=True)

    class Meta:
        ordering = ["name", "pk"]
        verbose_name = "помещение"
        verbose_name_plural = "Помещения"
        constraints = [
            models.CheckConstraint(condition=models.Q(capacity__gt=0), name="positive_capacity")
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("rooms:detail", kwargs={"slug": self.slug})
