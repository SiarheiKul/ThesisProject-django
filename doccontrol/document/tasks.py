from celery import shared_task
from .models import Document
import datetime


@shared_task
def check_review_dates():
    documents_to_review = Document.objects.filter(
        review_start_date__lte=datetime.date.today()
    )
    documents_review = ""
    for doc in documents_to_review:
        documents_review += f"{doc.type} "
        documents_review += f"{doc.code} "
        documents_review += f"\"{doc.name}\"\n"
    return f"Документы требующие пересмотра:\n{documents_review}"
