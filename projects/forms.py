from django import forms
from .models import Project, ProjectIdea, Module, Feature, Step, ProjectMember


class ProjectIdeaForm(forms.ModelForm):
    ref_links_raw = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 3,
            'placeholder': 'Paste URLs one per line...'
        }),
        label='Reference Links'
    )

    class Meta:
        model = ProjectIdea
        fields = ('title', 'raw_desc', 'ref_image', 'module_sketch')
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. AI-powered recipe app'}),
            'raw_desc': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Brain dump everything here...'}),
            'module_sketch': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Rough module ideas: Auth, Dashboard, API...'}),
        }

    def save(self, commit=True):
        instance = super().save(commit=False)
        raw = self.cleaned_data.get('ref_links_raw', '')
        instance.ref_links = [l.strip() for l in raw.splitlines() if l.strip()]
        if commit:
            instance.save()
        return instance


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ('name', 'description', 'ref_url', 'cover_image', 'category', 'status', 'phase', 'start_date', 'target_date')
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Project name'}),
            'description': forms.Textarea(attrs={'rows': 4, 'placeholder': 'What are you building?'}),
            'ref_url': forms.URLInput(attrs={'placeholder': 'https://inspiration.com'}),
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'target_date': forms.DateInput(attrs={'type': 'date'}),
            'category': forms.Select(),
            'status': forms.Select(),
            'phase': forms.Select(),
        }


class ModuleForm(forms.ModelForm):
    class Meta:
        model = Module
        fields = ('name', 'description', 'status', 'assigned_to')
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. Authentication, Dashboard, API'}),
            'description': forms.Textarea(attrs={'rows': 2, 'placeholder': 'What does this module cover?'}),
        }

    def __init__(self, *args, project=None, **kwargs):
        super().__init__(*args, **kwargs)
        if project and project.category == 'group':
            self.fields['assigned_to'].queryset = project.members.values_list('user', flat=True)
        else:
            self.fields['assigned_to'].widget = forms.HiddenInput()


class FeatureForm(forms.ModelForm):
    class Meta:
        model = Feature
        fields = ('name', 'description', 'ref_url', 'ref_image', 'status', 'priority', 'timeline_start', 'timeline_end', 'assigned_to', 'ai_agent')
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. JWT refresh flow'}),
            'description': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Describe this feature...'}),
            'ref_url': forms.URLInput(attrs={'placeholder': 'https://docs.example.com'}),
            'timeline_start': forms.DateInput(attrs={'type': 'date'}),
            'timeline_end': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, project=None, **kwargs):
        super().__init__(*args, **kwargs)
        if project:
            from ai_agents.models import AIAgent
            self.fields['ai_agent'].queryset = AIAgent.objects.filter(project=project)
            if project.category == 'solo':
                self.fields['assigned_to'].widget = forms.HiddenInput()


class StepForm(forms.ModelForm):
    class Meta:
        model = Step
        fields = ('title',)
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'Add a step...'}),
        }


class AddMemberForm(forms.ModelForm):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'placeholder': 'teammate@email.com'})
    )

    class Meta:
        model = ProjectMember
        fields = ('role',)

    def clean_email(self):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        email = self.cleaned_data['email']
        try:
            self.member_user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise forms.ValidationError('No DevFlow account found with that email.')
        return email