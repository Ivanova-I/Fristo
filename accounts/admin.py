from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import AppUser


@admin.register(AppUser)
class AppUserAdmin(UserAdmin):
    def get_readonly_fields(self, request, obj=None):
        parent = tuple(super().get_readonly_fields(request, obj))
        if request.user.is_superuser:
            return parent
        return parent + ('is_superuser', 'is_staff', 'groups', 'user_permissions')

    def has_change_permission(self, request, obj=None):
        if obj is not None and obj.is_superuser and not request.user.is_superuser:
            return False
        return super().has_change_permission(request, obj)
