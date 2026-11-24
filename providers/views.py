from django.contrib.auth.mixins import PermissionRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView, DetailView, ListView, UpdateView, DeleteView

from .forms import ProviderForm
from .models import Provider

class ProviderListView(ListView):
    model = Provider
    template_name = "providers/provider_list.html"


class ProviderDetailView(DetailView):
    model = Provider
    template_name = "providers/provider_detail.html"
    context_object_name = "provider"
    slug_field = "slug"
    slug_url_kwarg = "slug"

class ProviderCreateView(PermissionRequiredMixin,SuccessMessageMixin, CreateView):
    model = Provider
    form_class = ProviderForm
    template_name = "providers/provider_form.html"
    permission_required = "providers.add_provider"
    success_url = reverse_lazy("providers:provider-list")
    success_message = _("Provider created successfully.")

class ProviderUpdateView(PermissionRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Provider
    form_class = ProviderForm
    template_name = "providers/provider_form.html"
    permission_required = "providers.change_provider"
    success_message = _("Provider updated successfully")

class ProviderDeleteView(PermissionRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Provider
    template_name = "providers/provider_confirm_delete.html"
    permission_required = "providers.delete_provider"
    success_message = _("Provider deleted successfully")
    success_url = reverse_lazy("providers:provider-list")