import uuid
from django.db import models
from django.conf import settings


class ProjectIdea(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='ideas')
    title = models.CharField(max_length=200)
    raw_desc = models.TextField(help_text='Brain dump — anything goes')
    ref_links = models.JSONField(default=list, blank=True)
    ref_image = models.ImageField(upload_to='idea_refs/', null=True, blank=True)
    module_sketch = models.TextField(blank=True, help_text='Rough notes on modules/features')
    converted_to = models.OneToOneField(
        'Project', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='source_idea'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def is_converted(self):
        return self.converted_to is not None


class Project(models.Model):
    CATEGORY_CHOICES = [('solo', 'Solo Project'), ('group', 'Group Project')]
    STATUS_CHOICES = [
        ('idea', 'Idea'),
        ('planning', 'Planning'),
        ('active', 'Active'),
        ('paused', 'Paused'),
        ('done', 'Completed'),
    ]
    PHASE_CHOICES = [
        ('ideation', 'Ideation'),
        ('design', 'Design'),
        ('development', 'Development'),
        ('testing', 'Testing'),
        ('launch', 'Launch'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='owned_projects')
    name = models.CharField(max_length=200)
    description = models.TextField()
    ref_url = models.URLField(blank=True)
    cover_image = models.ImageField(upload_to='project_covers/', null=True, blank=True)
    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES, default='solo')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planning')
    phase = models.CharField(max_length=20, choices=PHASE_CHOICES, default='ideation')
    start_date = models.DateField(null=True, blank=True)
    target_date = models.DateField(null=True, blank=True)
    related_projects = models.ManyToManyField('self', blank=True, symmetrical=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return self.name

    @property
    def progress_percent(self):
        features = Feature.objects.filter(module__project=self)
        total_features = features.count()
        if total_features == 0:
            # No features at all — if project is marked done, show 100%
            return 100 if self.status == 'done' else 0
        # Try step-level granularity first
        total_steps = Step.objects.filter(feature__module__project=self).count()
        if total_steps > 0:
            done_steps = Step.objects.filter(feature__module__project=self, is_done=True).count()
            return round((done_steps / total_steps) * 100)
        # Fallback: feature-status-level progress
        done = features.filter(status='done').count()
        return round((done / total_features) * 100)

    @property
    def members_list(self):
        return self.members.select_related('user')


class ProjectMember(models.Model):
    ROLE_CHOICES = [
        ('lead', 'Lead'),
        ('backend', 'Backend Dev'),
        ('frontend', 'Frontend Dev'),
        ('fullstack', 'Fullstack Dev'),
        ('design', 'Designer'),
        ('devops', 'DevOps'),
        ('docs', 'Documentation'),
    ]
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='members')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='project_memberships')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='fullstack')
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('project', 'user')

    def __str__(self):
        return f'{self.user.display_name} → {self.project.name}'


class Module(models.Model):
    STATUS_CHOICES = [
        ('todo', 'To Do'),
        ('in_progress', 'In Progress'),
        ('review', 'In Review'),
        ('done', 'Done'),
    ]
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='modules')
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='assigned_modules'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='todo')
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'created_at']

    def __str__(self):
        return f'{self.project.name} / {self.name}'

    @property
    def progress_percent(self):
        total_features = self.features.count()
        if total_features == 0:
            return 100 if self.status == 'done' else 0
        # Try step-level granularity
        total_steps = Step.objects.filter(feature__module=self).count()
        if total_steps > 0:
            done_steps = Step.objects.filter(feature__module=self, is_done=True).count()
            return round((done_steps / total_steps) * 100)
        # Fallback: feature status
        done = self.features.filter(status='done').count()
        return round((done / total_features) * 100)


class Feature(models.Model):
    STATUS_CHOICES = [
        ('todo', 'To Do'),
        ('in_progress', 'In Progress'),
        ('review', 'In Review'),
        ('done', 'Done'),
    ]
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='features')
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    ref_url = models.URLField(blank=True)
    ref_image = models.ImageField(upload_to='feature_refs/', null=True, blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='assigned_features'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='todo')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    timeline_start = models.DateField(null=True, blank=True)
    timeline_end = models.DateField(null=True, blank=True)
    ai_agent = models.ForeignKey(
        'ai_agents.AIAgent', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='features'
    )
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'created_at']

    def __str__(self):
        return f'{self.module.name} / {self.name}'

    @property
    def steps_done(self):
        return self.steps.filter(is_done=True).count()

    @property
    def steps_total(self):
        return self.steps.count()


class Step(models.Model):
    feature = models.ForeignKey(Feature, on_delete=models.CASCADE, related_name='steps')
    title = models.CharField(max_length=300)
    is_done = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.title