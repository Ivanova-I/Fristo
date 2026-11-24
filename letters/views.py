from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView
from django.contrib.messages.views import SuccessMessageMixin

from fristo.mixins import OwnerMixin, UserFormMixin
from .forms import LetterForm
from .models import Letter


class LetterListView(OwnerMixin, ListView):
    model = Letter
    template_name = "letters/letter_list.html"

    def get_queryset(self):
        qs = super().get_queryset()
        status = self.request.GET.get("status")
        if status in Letter.Status.values:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        status = self.request.GET.get("status")
        data["current_status"] = status if status in Letter.Status.values else ""
        return data


class LetterDetailView(OwnerMixin, DetailView):
    model = Letter
    template_name = "letters/letter_detail.html"
    context_object_name = "letter"

    def get_queryset(self):
        return super().get_queryset().prefetch_related("contracts")


class LetterCreateView(OwnerMixin, UserFormMixin, SuccessMessageMixin, CreateView):
    model = Letter
    form_class = LetterForm
    template_name = "letters/letter_form.html"
    success_message = _("Letter created successfully")


class LetterUpdateView(OwnerMixin, UserFormMixin, SuccessMessageMixin, UpdateView):
    model = Letter
    form_class = LetterForm
    template_name = "letters/letter_form.html"
    success_message = _("Letter updated successfully")


class LetterDeleteView(OwnerMixin, SuccessMessageMixin, DeleteView):
    model = Letter
    template_name = "letters/letter_confirm_delete.html"
    success_message = _("Letter deleted successfully")
    success_url = reverse_lazy("letters:letter-list")
