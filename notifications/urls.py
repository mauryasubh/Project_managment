from django.urls import path
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required

@login_required
def mark_read(request, pk):
    from .models import Notification
    Notification.objects.filter(pk=pk, user=request.user).update(is_read=True)
    return JsonResponse({'ok': True})

urlpatterns = [
    path('notifications/<int:pk>/read/', mark_read, name='notification_read'),
]