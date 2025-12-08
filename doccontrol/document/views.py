from django.shortcuts import render, redirect
from .models import Document
from .forms import DocumentForm
from django.core.paginator import Paginator
from django.utils import timezone


def index(request):
    documents = Document.objects.all().order_by("-input_date")
    paginator = Paginator(documents, 15)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    context = {"page_obj": page_obj}
    return render(request, "document/index.html", context)


def add_document(request):
    if request.method == "POST":
        form = DocumentForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("index")
    else:
        form = DocumentForm()
    return render(request, "add_document.html", {"form": form})


def edit_document(request, pk):
    document = Document.objects.get(pk=pk)
    if request.method == "POST":
        form = DocumentForm(request.POST, instance=document)
        if form.is_valid():
            form.save()
            return redirect("index")
    else:
        form = DocumentForm(instance=document)
    return render(request, "edit_document.html", {"form": form})


def delete_document(request, pk):
    document = Document.objects.get(pk=pk)
    if request.method == "POST":
        document.delete()
        return redirect("index")
    return render(request, "delete_document.html", {"document": document})


def check_documents(request):
    expiring_docs = Document.objects.filter(review_start_date__lte=(timezone.now()))
    return render(request, "check_documents.html", {"expiring_docs": expiring_docs})
