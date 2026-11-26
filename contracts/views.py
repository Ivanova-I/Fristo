from datetime import date, timedelta
from django.db.models import Count, ProtectedError, Q
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView, TemplateView
from django.contrib.messages.views import SuccessMessageMixin
from fristo.mixins import OwnerMixin, UserFormMixin
from .forms import ContractForm, CategoryForm, TagForm, ContractSearchForm
from .models import Contract, Category, Tag
from letters.models import Letter



class ContractListView(OwnerMixin, ListView):
    model = Contract
    template_name = "contracts/contract_list.html"
    context_object_name = "contracts"
    FILTER_KEYS = ("q", "category", "tag", "sort")

    def get(self, request, *args, **kwargs):
        if "reset" in request.GET:
            request.session.pop("contract_filters", None)
            return redirect(reverse("contracts:contract-list"))
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        contracts = super().get_queryset().select_related("category", "provider")
        get_data = {k: v for k, v in self.request.GET.dict().items()
                    if k in self.FILTER_KEYS}

        if get_data:
            self.request.session["contract_filters"] = get_data
            form_data = get_data
        elif "contract_filters" in self.request.session:
            form_data = self.request.session["contract_filters"]
        else:
            form_data = {}
        self.search_form = ContractSearchForm(form_data, user=self.request.user)
        self.search_form.is_valid()
        q = self.search_form.cleaned_data.get("q")
        if q:
            contracts = contracts.filter(
                Q(name__icontains=q) | Q(notes__icontains=q)
            )
        category = self.search_form.cleaned_data.get("category")
        if category:
            contracts = contracts.filter(category=category)

        tag = self.search_form.cleaned_data.get("tag")
        if tag:
            contracts = contracts.filter(tags=tag)

        sort = self.search_form.cleaned_data.get("sort")
        if sort == "name":
            return contracts.order_by("name")
        if sort == "cost":
            return contracts.order_by("monthly_cost")
        today = date.today()
        return sorted(contracts, key=lambda c: self._sort_key(c, today))

    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        data["search_form"] = self.search_form
        return data

    def _sort_key(self, contract, today):
        deadline = contract.last_day_to_cancel(today=today)
        if deadline is None:
            return (True, today)
        return (False, deadline)


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard.html"

    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        today = date.today()

        contracts = Contract.objects.filter(user=self.request.user, is_active=True).select_related(
            "category", "provider"
        )
        due = []
        for c in contracts:
            days = c.days_left(today=today)
            if days is not None and 0 <= days <= 30:
                c.days = days
                due.append(c)

        due.sort(key=lambda c: c.days)
        data["upcoming_contracts"] = due

        data["upcoming_letters"] = (
            Letter.objects.filter(
                user=self.request.user,
                respond_by__isnull=False,
                respond_by__lte=today + timedelta(days=30),
                status=Letter.Status.OPEN,
            )
        )

        return data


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
    success_message = _("Contract created successfully")


class ContractUpdateView(OwnerMixin, UserFormMixin, SuccessMessageMixin, UpdateView):
    model = Contract
    form_class = ContractForm
    template_name = "contracts/contract_form.html"
    success_message = _("Contract updated successfully")


class ContractDeleteView(OwnerMixin, SuccessMessageMixin, DeleteView):
    model = Contract
    template_name = "contracts/contract_confirm_delete.html"
    success_message = _("Contract deleted successfully")
    success_url = reverse_lazy("contracts:contract-list")


class CategoryListView(OwnerMixin, ListView):
    model = Category

    def get_queryset(self):
        qs = super().get_queryset()
        return qs.annotate(contract_count=Count("contracts"))


class CategoryCreateView(OwnerMixin, UserFormMixin, SuccessMessageMixin, CreateView):
    model = Category
    form_class = CategoryForm
    success_message = _("Category created successfully")
    success_url = reverse_lazy("contracts:category-list")


class CategoryUpdateView(OwnerMixin, UserFormMixin, SuccessMessageMixin, UpdateView):
    model = Category
    form_class = CategoryForm
    success_message = _("Category updated successfully")
    success_url = reverse_lazy("contracts:category-list")


class CategoryDeleteView(OwnerMixin, SuccessMessageMixin, DeleteView):
    model = Category
    template_name = "contracts/category_confirm_delete.html"
    success_message = _("Category deleted successfully")
    success_url = reverse_lazy("contracts:category-list")

    def form_valid(self, form):
        try:
            return super().form_valid(form)
        except ProtectedError:
            messages.error(self.request, _("This category still has contracts. Move or delete them first."))

        return redirect(self.get_success_url())


class TagListView(OwnerMixin, ListView):
    model = Tag

    def get_queryset(self):
        return super().get_queryset().annotate(contract_count=Count("contracts"))


class TagCreateView(OwnerMixin, UserFormMixin, SuccessMessageMixin, CreateView):
    model = Tag
    form_class = TagForm
    success_message = _("Tag created successfully")
    success_url = reverse_lazy("contracts:tag-list")


class TagUpdateView(OwnerMixin, UserFormMixin, SuccessMessageMixin, UpdateView):
    model = Tag
    form_class = TagForm
    success_message = _("Tag updated successfully")
    success_url = reverse_lazy("contracts:tag-list")


class TagDeleteView(OwnerMixin, SuccessMessageMixin, DeleteView):
    model = Tag
    success_message = _("Tag deleted successfully")
    success_url = reverse_lazy("contracts:tag-list")
