from django.db import models
from django.conf import settings


class AIAgent(models.Model):
    PROVIDER_CHOICES = [
        ('claude', 'Claude (Anthropic)'),
        ('openai', 'GPT-4 / ChatGPT'),
        ('gemini', 'Gemini (Google)'),
        ('copilot', 'GitHub Copilot'),
        ('grok', 'Grok (xAI)'),
        ('custom', 'Custom / Other'),
    ]
    ROLE_CHOICES = [
        ('backend', 'Backend'),
        ('frontend', 'Frontend'),
        ('fullstack', 'Fullstack'),
        ('devops', 'DevOps'),
        ('design', 'Design'),
        ('docs', 'Documentation'),
        ('testing', 'Testing'),
    ]

    project = models.ForeignKey(
        'projects.Project', on_delete=models.CASCADE, related_name='ai_agents'
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='ai_agents'
    )
    name = models.CharField(max_length=100)
    provider = models.CharField(max_length=20, choices=PROVIDER_CHOICES)
    role_focus = models.CharField(max_length=20, choices=ROLE_CHOICES)
    model_version = models.CharField(max_length=100, blank=True, help_text='e.g. claude-sonnet-4-5')
    system_prompt = models.TextField(blank=True, help_text='Custom instructions for this agent')
    avatar_color = models.CharField(max_length=7, default='#6c8ef5', help_text='Hex color')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.get_provider_display()})'

    @property
    def provider_icon(self):
        icons = {
            'claude': '🤖', 'openai': '⚡', 'gemini': '💎',
            'copilot': '🐙', 'grok': '🌟', 'custom': '🔧',
        }
        return icons.get(self.provider, '🤖')