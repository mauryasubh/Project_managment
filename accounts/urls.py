from django.urls import path
from . import views

urlpatterns = [
    path('accounts/register/', views.register_view, name='register'),
    path('accounts/login/',    views.login_view,    name='login'),
    path('accounts/logout/',   views.logout_view,   name='logout'),
    path('accounts/profile/',  views.profile_view,  name='profile'),
    path('accounts/theme/',    views.theme_toggle,  name='theme_toggle'),
]