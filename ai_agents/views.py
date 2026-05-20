from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import AIAgent
from .forms import AIAgentForm
from projects.models import Project


@login_required
def agent_list(request, project_pk):
    project = get_object_or_404(Project, pk=project_pk)
    agents = AIAgent.objects.filter(project=project)
    form = AIAgentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        agent = form.save(commit=False)
        agent.project = project
        agent.created_by = request.user
        agent.save()
        messages.success(request, f'Agent "{agent.name}" added.')
        return redirect('agent_list', project_pk=project_pk)
    return render(request, 'projects/agent_list.html', {
        'project': project, 'agents': agents, 'form': form,
    })


@login_required
def agent_delete(request, project_pk, pk):
    agent = get_object_or_404(AIAgent, pk=pk, project__pk=project_pk)
    if request.method == 'POST':
        agent.delete()
        messages.success(request, 'Agent removed.')
    return redirect('agent_list', project_pk=project_pk)