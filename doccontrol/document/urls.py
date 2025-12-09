from django.urls import path
from .views import *

urlpatterns = [
    path("", index, name="index"),
    path("add/", add_document, name="add_document"),
    path("<int:pk>/edit/", edit_document, name="edit_document"),
    path("<int:pk>/delete/", delete_document, name="delete_document"),
    path("check-documents/", check_documents, name="check_documents"),
]
