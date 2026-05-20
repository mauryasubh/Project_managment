from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import Project, ProjectIdea, Module, Feature, Step, ProjectMember
from .forms import ProjectForm, ProjectIdeaForm, ModuleForm, FeatureForm, StepForm, AddMemberForm


def landing_page(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'projects/landing.html')


# ── Dashboard ─────────────────────────────────────────────────────────────────

@login_required
def dashboard(request):
    user = request.user
    owned = Project.objects.filter(owner=user)
    member_of = Project.objects.filter(members__user=user).exclude(owner=user)
    projects = (owned | member_of).distinct().order_by('-updated_at')
    ideas = ProjectIdea.objects.filter(owner=user, converted_to=None)[:5]
    from calendar_booking.models import WorkSession
    from django.utils import timezone
    upcoming_sessions = WorkSession.objects.filter(
        user=user, start_time__gte=timezone.now()
    ).select_related('project', 'feature')[:5]
    context = {
        'projects': projects,
        'ideas': ideas,
        'upcoming_sessions': upcoming_sessions,
        'total_projects': projects.count(),
        'active_projects': projects.filter(status='active').count(),
        'done_projects': projects.filter(status='done').count(),
    }
    return render(request, 'dashboard/dashboard.html', context)


# ── Ideas ─────────────────────────────────────────────────────────────────────

@login_required
def idea_list(request):
    ideas = ProjectIdea.objects.filter(owner=request.user)
    return render(request, 'projects/idea_list.html', {'ideas': ideas})


@login_required
def idea_create(request):
    form = ProjectIdeaForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        idea = form.save(commit=False)
        idea.owner = request.user
        idea.save()
        messages.success(request, 'Idea saved to your vault!')
        return redirect('idea_list')
    return render(request, 'projects/idea_form.html', {'form': form, 'title': 'Capture Idea'})


@login_required
def idea_detail(request, pk):
    idea = get_object_or_404(ProjectIdea, pk=pk, owner=request.user)
    return render(request, 'projects/idea_detail.html', {'idea': idea})


@login_required
def idea_convert(request, pk):
    idea = get_object_or_404(ProjectIdea, pk=pk, owner=request.user)
    if idea.is_converted:
        return redirect('project_detail', pk=idea.converted_to.pk)
    form = ProjectForm(request.POST or None, request.FILES or None, initial={
        'name': idea.title,
        'description': idea.raw_desc,
    })
    if request.method == 'POST' and form.is_valid():
        project = form.save(commit=False)
        project.owner = request.user
        project.save()
        idea.converted_to = project
        idea.save()
        messages.success(request, f'"{project.name}" is ready! Now add your modules.')
        return redirect('module_list', pk=project.pk)
    return render(request, 'projects/idea_convert.html', {'form': form, 'idea': idea})


# ── Projects ──────────────────────────────────────────────────────────────────

@login_required
def project_list(request):
    user = request.user
    owned = Project.objects.filter(owner=user)
    member_of = Project.objects.filter(members__user=user).exclude(owner=user)
    projects = (owned | member_of).distinct().order_by('-updated_at')
    q = request.GET.get('q', '')
    if q:
        projects = projects.filter(Q(name__icontains=q) | Q(description__icontains=q))
    status_filter = request.GET.get('status', '')
    if status_filter:
        projects = projects.filter(status=status_filter)
    return render(request, 'projects/project_list.html', {
        'projects': projects, 'q': q, 'status_filter': status_filter,
        'status_choices': Project.STATUS_CHOICES,
    })


@login_required
def project_create(request):
    form = ProjectForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        project = form.save(commit=False)
        project.owner = request.user
        project.save()
        messages.success(request, f'Project "{project.name}" created!')
        return redirect('module_list', pk=project.pk)
    return render(request, 'projects/project_form.html', {'form': form, 'title': 'New Project'})


@login_required
def project_detail(request, pk):
    project = get_object_or_404(Project, pk=pk)
    _check_access(request.user, project)
    modules = project.modules.prefetch_related('features', 'features__steps')
    from ai_agents.models import AIAgent
    agents = AIAgent.objects.filter(project=project)
    from calendar_booking.models import WorkSession
    from django.utils import timezone
    sessions = WorkSession.objects.filter(
        project=project, user=request.user, start_time__gte=timezone.now()
    )[:3]
    return render(request, 'projects/project_detail.html', {
        'project': project, 'modules': modules, 'agents': agents, 'sessions': sessions,
    })


@login_required
def project_edit(request, pk):
    project = get_object_or_404(Project, pk=pk, owner=request.user)
    form = ProjectForm(request.POST or None, request.FILES or None, instance=project)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Project updated.')
        return redirect('project_detail', pk=project.pk)
    return render(request, 'projects/project_form.html', {'form': form, 'project': project, 'title': 'Edit Project'})


@login_required
def project_delete(request, pk):
    project = get_object_or_404(Project, pk=pk, owner=request.user)
    if request.method == 'POST':
        name = project.name
        project.delete()
        messages.success(request, f'"{name}" deleted.')
        return redirect('project_list')
    return render(request, 'projects/project_confirm_delete.html', {'project': project})


# ── Flow View ─────────────────────────────────────────────────────────────────

@login_required
def project_flow(request, pk):
    project = get_object_or_404(Project, pk=pk)
    _check_access(request.user, project)
    members = project.members.select_related('user').prefetch_related(
        'user__assigned_features', 'user__assigned_modules'
    )
    all_features = Feature.objects.filter(
        module__project=project
    ).select_related('module', 'assigned_to', 'ai_agent').order_by('timeline_start')
    return render(request, 'projects/project_flow.html', {
        'project': project, 'members': members, 'all_features': all_features,
    })


# ── Members ───────────────────────────────────────────────────────────────────

@login_required
def member_manage(request, pk):
    project = get_object_or_404(Project, pk=pk, owner=request.user)
    form = AddMemberForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        member_user = form.member_user
        if ProjectMember.objects.filter(project=project, user=member_user).exists():
            messages.warning(request, 'That user is already a member.')
        elif member_user == request.user:
            messages.warning(request, 'You are already the owner.')
        else:
            ProjectMember.objects.create(
                project=project, user=member_user, role=form.cleaned_data['role']
            )
            messages.success(request, f'{member_user.display_name} added!')
        return redirect('member_manage', pk=project.pk)
    members = project.members.select_related('user')
    return render(request, 'projects/members.html', {
        'project': project, 'form': form, 'members': members,
    })


@login_required
def member_remove(request, pk, member_pk):
    project = get_object_or_404(Project, pk=pk, owner=request.user)
    member = get_object_or_404(ProjectMember, pk=member_pk, project=project)
    if request.method == 'POST':
        member.delete()
        messages.success(request, 'Member removed.')
    return redirect('member_manage', pk=project.pk)


# ── Modules ───────────────────────────────────────────────────────────────────

@login_required
def module_list(request, pk):
    project = get_object_or_404(Project, pk=pk)
    _check_access(request.user, project)
    modules = project.modules.prefetch_related('features')
    form = ModuleForm(request.POST or None, project=project)
    if request.method == 'POST' and form.is_valid():
        module = form.save(commit=False)
        module.project = project
        module.order = project.modules.count()
        module.save()
        messages.success(request, f'Module "{module.name}" added.')
        return redirect('module_list', pk=project.pk)
    return render(request, 'projects/module_list.html', {
        'project': project, 'modules': modules, 'form': form,
    })


@login_required
def module_edit(request, pk, module_pk):
    project = get_object_or_404(Project, pk=pk, owner=request.user)
    module = get_object_or_404(Module, pk=module_pk, project=project)
    form = ModuleForm(request.POST or None, instance=module, project=project)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Module updated.')
        return redirect('module_list', pk=project.pk)
    return render(request, 'projects/module_form.html', {
        'form': form, 'project': project, 'module': module,
    })


@login_required
def module_delete(request, pk, module_pk):
    project = get_object_or_404(Project, pk=pk, owner=request.user)
    module = get_object_or_404(Module, pk=module_pk, project=project)
    if request.method == 'POST':
        module.delete()
        messages.success(request, 'Module deleted.')
    return redirect('module_list', pk=project.pk)


# ── Features ──────────────────────────────────────────────────────────────────

@login_required
def feature_list(request, pk, module_pk):
    project = get_object_or_404(Project, pk=pk)
    _check_access(request.user, project)
    module = get_object_or_404(Module, pk=module_pk, project=project)
    form = FeatureForm(request.POST or None, request.FILES or None, project=project)
    if request.method == 'POST' and form.is_valid():
        feature = form.save(commit=False)
        feature.module = module
        feature.order = module.features.count()
        feature.save()
        messages.success(request, f'Feature "{feature.name}" added.')
        return redirect('feature_list', pk=project.pk, module_pk=module.pk)
    features = module.features.select_related('assigned_to', 'ai_agent').prefetch_related('steps')
    return render(request, 'projects/feature_list.html', {
        'project': project, 'module': module, 'features': features, 'form': form,
    })


@login_required
def feature_detail(request, pk, module_pk, feature_pk):
    project = get_object_or_404(Project, pk=pk)
    _check_access(request.user, project)
    module = get_object_or_404(Module, pk=module_pk, project=project)
    feature = get_object_or_404(Feature, pk=feature_pk, module=module)
    step_form = StepForm(request.POST or None)
    if request.method == 'POST' and 'add_step' in request.POST and step_form.is_valid():
        step = step_form.save(commit=False)
        step.feature = feature
        step.order = feature.steps.count()
        step.save()
        return redirect('feature_detail', pk=pk, module_pk=module_pk, feature_pk=feature_pk)
    return render(request, 'projects/feature_detail.html', {
        'project': project, 'module': module, 'feature': feature, 'step_form': step_form,
    })


@login_required
def feature_edit(request, pk, module_pk, feature_pk):
    project = get_object_or_404(Project, pk=pk, owner=request.user)
    module = get_object_or_404(Module, pk=module_pk, project=project)
    feature = get_object_or_404(Feature, pk=feature_pk, module=module)
    form = FeatureForm(request.POST or None, request.FILES or None, instance=feature, project=project)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Feature updated.')
        return redirect('feature_detail', pk=pk, module_pk=module_pk, feature_pk=feature_pk)
    return render(request, 'projects/feature_form.html', {
        'form': form, 'project': project, 'module': module, 'feature': feature,
    })


@login_required
def feature_delete(request, pk, module_pk, feature_pk):
    project = get_object_or_404(Project, pk=pk, owner=request.user)
    module = get_object_or_404(Module, pk=module_pk, project=project)
    feature = get_object_or_404(Feature, pk=feature_pk, module=module)
    if request.method == 'POST':
        feature.delete()
        messages.success(request, 'Feature deleted.')
    return redirect('feature_list', pk=pk, module_pk=module_pk)


@login_required
def step_toggle(request, pk, module_pk, feature_pk, step_pk):
    project = get_object_or_404(Project, pk=pk)
    _check_access(request.user, project)
    step = get_object_or_404(Step, pk=step_pk)
    step.is_done = not step.is_done
    step.save(update_fields=['is_done'])
    return redirect('feature_detail', pk=pk, module_pk=module_pk, feature_pk=feature_pk)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _check_access(user, project):
    from django.core.exceptions import PermissionDenied
    is_owner = project.owner == user
    is_member = project.members.filter(user=user).exists()
    if not (is_owner or is_member):
        raise PermissionDenied