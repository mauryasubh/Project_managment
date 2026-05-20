from django.urls import path
from . import views

urlpatterns = [
    # dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    path('', views.landing_page, name='home'),

    # ideas
    path('ideas/', views.idea_list, name='idea_list'),
    path('ideas/new/', views.idea_create, name='idea_create'),
    path('ideas/<int:pk>/', views.idea_detail, name='idea_detail'),
    path('ideas/<int:pk>/convert/', views.idea_convert, name='idea_convert'),

    # projects
    path('projects/', views.project_list, name='project_list'),
    path('projects/new/', views.project_create, name='project_create'),
    path('projects/<uuid:pk>/', views.project_detail, name='project_detail'),
    path('projects/<uuid:pk>/edit/', views.project_edit, name='project_edit'),
    path('projects/<uuid:pk>/delete/', views.project_delete, name='project_delete'),
    path('projects/<uuid:pk>/flow/', views.project_flow, name='project_flow'),
    path('projects/<uuid:pk>/members/', views.member_manage, name='member_manage'),
    path('projects/<uuid:pk>/members/<int:member_pk>/remove/', views.member_remove, name='member_remove'),

    # modules
    path('projects/<uuid:pk>/modules/', views.module_list, name='module_list'),
    path('projects/<uuid:pk>/modules/<int:module_pk>/edit/', views.module_edit, name='module_edit'),
    path('projects/<uuid:pk>/modules/<int:module_pk>/delete/', views.module_delete, name='module_delete'),

    # features
    path('projects/<uuid:pk>/modules/<int:module_pk>/features/', views.feature_list, name='feature_list'),
    path('projects/<uuid:pk>/modules/<int:module_pk>/features/<int:feature_pk>/', views.feature_detail, name='feature_detail'),
    path('projects/<uuid:pk>/modules/<int:module_pk>/features/<int:feature_pk>/edit/', views.feature_edit, name='feature_edit'),
    path('projects/<uuid:pk>/modules/<int:module_pk>/features/<int:feature_pk>/delete/', views.feature_delete, name='feature_delete'),
    path('projects/<uuid:pk>/modules/<int:module_pk>/features/<int:feature_pk>/steps/<int:step_pk>/toggle/', views.step_toggle, name='step_toggle'),
]