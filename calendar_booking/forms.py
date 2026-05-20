from django import forms
from .models import WorkSession


class WorkSessionForm(forms.ModelForm):
    class Meta:
        model = WorkSession
        fields = ('title', 'project', 'module', 'feature', 'notes', 'start_time', 'end_time', 'reminder_minutes')
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. Build JWT refresh flow'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'placeholder': 'What do you plan to accomplish?'}),
            'start_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'end_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user:
            from projects.models import Project, Module, Feature
            from django.db.models import Q
            user_projects = Project.objects.filter(
                Q(owner=user) | Q(members__user=user)
            ).distinct()
            self.fields['project'].queryset = user_projects
            self.fields['module'].queryset = Module.objects.filter(project__in=user_projects)
            self.fields['feature'].queryset = Feature.objects.filter(module__project__in=user_projects)
        self.fields['module'].required = False
        self.fields['feature'].required = False