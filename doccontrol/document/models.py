from django.db import models
import datetime

from django.db.models import IntegerField


class Document(models.Model):

    type = models.CharField(max_length=50, verbose_name="Вид документа")
    name = models.CharField(
        max_length=500, unique=True, verbose_name="Наименование документа"
    )
    code = models.CharField(
        max_length=75, unique=True, verbose_name="Кодовое обозначение документа"
    )
    input_date = models.DateField(
        null=True,
        verbose_name="Срок введения в действие документа",
        help_text="Формат даты ГГГГ-ММ-ДД",
    )
    expiration_date = models.DateField(
        null=True,
        verbose_name="Срок окончания действия документа",
        help_text="Формат даты ГГГГ-ММ-ДД",
    )
    time_for_revision = IntegerField(
        default=30, verbose_name="Количство дней на пересмотр документа"
    )
    review_start_date = models.DateField(blank=True, null=True)

    def save(self, *args, **kwargs):
        if not self.review_start_date:
            self.review_start_date = self.expiration_date - datetime.timedelta(
                days=self.time_for_revision
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.code})"
