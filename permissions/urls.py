from django.urls import path
from . import views

urlpatterns = [
    # Permissions par arbre
    path('trees/<int:tree_id>/permissions/', views.TreePermissionListView.as_view(), name='tree-permissions'),
    path('trees/<int:tree_id>/permissions/<int:pk>/', views.PermissionDetailView.as_view(), name='permission-detail'),
    
    # Liens de partage
    path('trees/<int:tree_id>/share-links/', views.ShareLinkListCreateView.as_view(), name='share-links'),
    path('trees/<int:tree_id>/share-links/<int:pk>/', views.ShareLinkDetailView.as_view(), name='share-link-detail'),
    
    # Utilisation des liens
    path('use-share-link/', views.use_share_link, name='use-share-link'),
    path('my-permissions/', views.my_permissions, name='my-permissions'),
]