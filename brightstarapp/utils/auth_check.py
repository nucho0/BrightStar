from django.http import JsonResponse
from django.shortcuts import redirect
from functools import wraps

def check_auth(required_roles=None, ajax=True):
    if required_roles is None:
        required_roles = []

    if not isinstance(required_roles, (list, tuple)):
        required_roles = [required_roles]

    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):

            if not request.user.is_authenticated:
                if ajax:
                    return JsonResponse(
                        {"success": False, "message": "Not authenticated. Please log in."},
                        status=401
                    )
                else:
                    return redirect("login")

            user_role = getattr(request.user, "role", None)

            if user_role not in required_roles:
                if ajax:
                    return JsonResponse(
                        {"success": False, "message": "Insufficient privileges."},
                        status=403
                    )
                else:
                    request.session["error_message"] = "You do not have permission."
                    return redirect("login")

            return view_func(request, *args, **kwargs)

        return wrapper
    return decorator
