from django.contrib.auth.mixins import LoginRequiredMixin


class OwnerMixin(LoginRequiredMixin):
    owner_field = 'user'

    def get_queryset(self):
        return super().get_queryset().filter(**{self.owner_field: self.request.user})


class UserFormMixin(LoginRequiredMixin):
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)
