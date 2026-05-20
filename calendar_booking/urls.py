from django.urls import path
from . import views

urlpatterns = [
    path('calendar/', views.session_list, name='session_list'),
    path('calendar/book/', views.session_book, name='session_book'),
    path('calendar/book/feature/<int:feature_pk>/', views.session_book, name='session_book_feature'),
    path('calendar/<uuid:pk>/edit/', views.session_edit, name='session_edit'),
    path('calendar/<uuid:pk>/cancel/', views.session_cancel, name='session_cancel'),
]