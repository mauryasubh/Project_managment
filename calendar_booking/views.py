from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from .models import WorkSession
from .forms import WorkSessionForm


@login_required
def session_list(request):
    now = timezone.now()
    upcoming = WorkSession.objects.filter(user=request.user, start_time__gte=now).select_related('project', 'feature')
    past = WorkSession.objects.filter(user=request.user, end_time__lt=now).select_related('project', 'feature')[:10]
    return render(request, 'calendar/session_list.html', {
        'upcoming': upcoming, 'past': past,
    })


@login_required
def session_book(request, feature_pk=None):
    initial = {}
    if feature_pk:
        from projects.models import Feature
        feature = get_object_or_404(Feature, pk=feature_pk)
        initial = {
            'title': f'Work on: {feature.name}',
            'project': feature.module.project,
            'module': feature.module,
            'feature': feature,
        }
    form = WorkSessionForm(request.POST or None, user=request.user, initial=initial)
    if request.method == 'POST' and form.is_valid():
        session = form.save(commit=False)
        session.user = request.user
        session.save()
        _schedule_reminder(session)
        messages.success(request, f'Session "{session.title}" booked! Reminder set.')
        return redirect('session_list')
    return render(request, 'calendar/session_form.html', {'form': form, 'title': 'Book Work Session'})


@login_required
def session_edit(request, pk):
    session = get_object_or_404(WorkSession, pk=pk, user=request.user)
    form = WorkSessionForm(request.POST or None, instance=session, user=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        _schedule_reminder(session)
        messages.success(request, 'Session updated.')
        return redirect('session_list')
    return render(request, 'calendar/session_form.html', {'form': form, 'title': 'Edit Session', 'session': session})


@login_required
def session_cancel(request, pk):
    session = get_object_or_404(WorkSession, pk=pk, user=request.user)
    if request.method == 'POST':
        session.delete()
        messages.success(request, 'Session cancelled.')
    return redirect('session_list')


def _schedule_reminder(session):
    from .tasks import send_session_reminder
    from django.utils import timezone
    import datetime
    remind_at = session.start_time - datetime.timedelta(minutes=session.reminder_minutes)
    if remind_at > timezone.now():
        send_session_reminder.apply_async(args=[str(session.id)], eta=remind_at)