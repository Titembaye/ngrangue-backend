from django.urls import path
from . import views

urlpatterns = [
    # Médias
    path('', views.MediaListCreateView.as_view(), name='media-list-create'),
    path('<int:pk>/', views.MediaDetailView.as_view(), name='media-detail'),
    path('person/<int:person_id>/', views.person_media, name='person-media'),
    
    # Tags
    path('tags/', views.MediaTagListCreateView.as_view(), name='media-tag-list-create'),
    path('tags/<int:pk>/', views.MediaTagDetailView.as_view(), name='media-tag-detail'),
    
    # Assignation de tags
    path('<int:media_id>/tags/', views.assign_tag_to_media, name='assign-tag'),
    path('<int:media_id>/tags/<int:tag_id>/', views.remove_tag_from_media, name='remove-tag'),
]