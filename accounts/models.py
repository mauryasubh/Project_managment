import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = [('admin', 'Admin'), ('member', 'Member')]
    THEME_CHOICES = [('dark', 'Dark'), ('light', 'Light')]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    bio = models.TextField(blank=True, max_length=300)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='member')
    theme = models.CharField(max_length=10, choices=THEME_CHOICES, default='dark')

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    def __str__(self):
        return self.email

    @property
    def display_name(self):
        return self.get_full_name() or self.username