from django.urls import path
from . import views

urlpatterns = [
    path('', views.global_search, name='global-search'),
    path('persons/', views.search_persons, name='search-persons'),
    path('suggestions/', views.search_suggestions, name='search-suggestions'),
]