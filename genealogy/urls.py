from django.urls import path
from . import views

urlpatterns = [
    # Trees
    path('trees/', views.TreeListCreateView.as_view(), name='tree-list-create'),
    path('trees/<int:pk>/', views.TreeDetailView.as_view(), name='tree-detail'),
    path('trees/<int:tree_id>/statistics/', views.tree_statistics, name='tree-statistics'),
    
    # Persons
    path('persons/', views.PersonListCreateView.as_view(), name='person-list-create'),
    path('persons/<int:pk>/', views.PersonDetailView.as_view(), name='person-detail'),
    
    # Relationships
    path('relationships/', views.RelationshipListCreateView.as_view(), name='relationship-list-create'),
    path('relationships/<int:pk>/', views.RelationshipDetailView.as_view(), name='relationship-detail'),
    
    # Events
    path('events/', views.EventListCreateView.as_view(), name='event-list-create'),
    path('events/<int:pk>/', views.EventDetailView.as_view(), name='event-detail'),
]