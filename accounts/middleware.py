import time

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.http import JsonResponse
from django.shortcuts import redirect
from django.utils.translation import gettext as _


class IdleTimeoutMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            last_activity = request.session.get("last_activity")
            if last_activity and (time.time() - last_activity) > settings.IDLE_TIMEOUT:
                logout(request)
                if request.path.startswith("/api/"):
                    return JsonResponse(
                        {"detail": _("Session expired.")},
                        status=401,
                    )
                messages.success(request, _("Warning! Your session expired. Please log in again."))
                return redirect("login")
            request.session["last_activity"] = time.time()
        return self.get_response(request)