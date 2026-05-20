from django import forms
from .models import AIAgent


class AIAgentForm(forms.ModelForm):
    class Meta:
        model = AIAgent
        fields = ('name', 'provider', 'role_focus', 'model_version', 'system_prompt', 'avatar_color')
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. Claude Backend'}),
            'model_version': forms.TextInput(attrs={'placeholder': 'e.g. claude-sonnet-4-5'}),
            'system_prompt': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Custom context for this agent...'}),
            'avatar_color': forms.TextInput(attrs={'type': 'color'}),
        }