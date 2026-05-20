from django.urls import path
from . import views

urlpatterns = [
    path('projects/<uuid:project_pk>/agents/', views.agent_list, name='agent_list'),
    path('projects/<uuid:project_pk>/agents/<int:pk>/delete/', views.agent_delete, name='agent_delete'),
]