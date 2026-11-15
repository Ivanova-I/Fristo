from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView
from django.contrib.messages.views import SuccessMessageMixin
from fristo.mixins import OwnerMixin, UserFormMixin
from .forms import ContractForm
from .models import Contract


class ContractListView(OwnerMixin, ListView):
    model = Contract
    template_name = 'contracts/contract_list.html'
    context_object_name = 'contracts'

    def get_queryset(self):
        return super().get_queryset().select_related('category', 'provider')


class ContractDetailView(OwnerMixin, DetailView):
    model = Contract
    template_name = "contracts/contract_detail.html"
    context_object_name = "contract"

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .select_related("category", "provider")
            .prefetch_related("tags")
        )


class ContractCreateView(OwnerMixin, UserFormMixin, SuccessMessageMixin, CreateView):
    model = Contract
    form_class = ContractForm
    template_name = "contracts/contract_form.html"
    success_message = _('Contract created successfully')


class ContractUpdateView(OwnerMixin, UserFormMixin, SuccessMessageMixin,  UpdateView):
    model = Contract
    form_class = ContractForm
    template_name = "contracts/contract_form.html"
    success_message = _('Contract updated successfully')


class ContractDeleteView(OwnerMixin, SuccessMessageMixin, DeleteView):
    model = Contract
    template_name = "contracts/contract_confirm_delete.html"
    success_message = _('Contract deleted successfully')
    success_url = reverse_lazy('contracts:contract-list')
