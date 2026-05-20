import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone


class WorkSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='work_sessions')
    project = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='work_sessions')
    feature = models.ForeignKey(
        'projects.Feature', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='work_sessions'
    )
    module = models.ForeignKey(
        'projects.Module', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='work_sessions'
    )
    title = models.CharField(max_length=300)
    notes = models.TextField(blank=True)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    reminder_minutes = models.PositiveIntegerField(default=15)
    reminder_sent = models.BooleanField(default=False)
    email_confirmed = models.BooleanField(default=False)
    calendar_event_id = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['start_time']

    def __str__(self):
        return f'{self.title} — {self.start_time.strftime("%b %d %H:%M")}'

    @property
    def duration_minutes(self):
        delta = self.end_time - self.start_time
        return int(delta.total_seconds() / 60)

    @property
    def is_upcoming(self):
        return self.start_time > timezone.now()

    @property
    def is_past(self):
        return self.end_time < timezone.now()