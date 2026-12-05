from django.db import DatabaseError
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from menu.models import Category


def home(request):
    # Logged-in users go to their dashboard
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')
    return render(request, 'home.html')


@never_cache
@require_safe
def health(request):
    # Small database check used by the keep-alive ping
    try:
        Category.objects.exists()
    except DatabaseError:
        return HttpResponse("database unavailable", status=503, content_type="text/plain")
    return HttpResponse("ok", content_type="text/plain")
