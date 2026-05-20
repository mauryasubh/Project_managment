from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone


@shared_task
def send_session_reminder(session_id):
    from .models import WorkSession
    try:
        session = WorkSession.objects.select_related('user', 'project', 'feature').get(id=session_id)
    except WorkSession.DoesNotExist:
        return

    if session.reminder_sent:
        return

    subject = f'⏰ DevFlow Reminder: {session.title}'
    body = f"""
Hi {session.user.display_name},

Your work session is coming up soon!

📌 Session: {session.title}
🗂  Project: {session.project.name}
{'🔧 Feature: ' + session.feature.name if session.feature else ''}
🕐 Start:   {session.start_time.strftime('%B %d, %Y at %H:%M UTC')}
🕑 End:     {session.end_time.strftime('%H:%M UTC')} ({session.duration_minutes} mins)

📝 Notes:
{session.notes or 'No notes added.'}

Good luck! 🚀
— DevFlow
"""
    send_mail(
        subject=subject,
        message=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[session.user.email],
        fail_silently=True,
    )
    session.reminder_sent = True
    session.save(update_fields=['reminder_sent'])