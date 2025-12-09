from django import forms
from .models import Document


class DocumentForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = [
            "type",
            "code",
            "name",
            "input_date",
            "expiration_date",
            "time_for_revision",
        ]
