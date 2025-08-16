from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model
from genealogy.models import Tree
from .models import Permission, ShareLink
from .serializers import (
    PermissionSerializer, ShareLinkSerializer, CreatePermissionSerializer
)
import secrets

User = get_user_model()

class TreePermissionListView(generics.ListCreateAPIView):
    serializer_class = PermissionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        tree_id = self.kwargs['tree_id']
        tree = get_object_or_404(Tree, id=tree_id, owner=self.request.user)
        return Permission.objects.filter(tree=tree)

    def create(self, request, *args, **kwargs):
        tree_id = self.kwargs['tree_id']
        tree = get_object_or_404(Tree, id=tree_id, owner=request.user)
        
        serializer = CreatePermissionSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user_email']
            role = serializer.validated_data['role']
            expires_at = serializer.validated_data.get('expires_at')
            
            # Vérifier si la permission existe déjà
            permission, created = Permission.objects.get_or_create(
                tree=tree,
                user=user,
                defaults={
                    'role': role,
                    'granted_by': request.user,
                    'expires_at': expires_at
                }
            )
            
            if not created:
                # Mettre à jour la permission existante
                permission.role = role
                permission.expires_at = expires_at
                permission.is_active = True
                permission.save()
            
            response_serializer = PermissionSerializer(permission)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class PermissionDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PermissionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        tree_id = self.kwargs['tree_id']
        tree = get_object_or_404(Tree, id=tree_id, owner=self.request.user)
        return Permission.objects.filter(tree=tree)

class ShareLinkListCreateView(generics.ListCreateAPIView):
    serializer_class = ShareLinkSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        tree_id = self.kwargs['tree_id']
        tree = get_object_or_404(Tree, id=tree_id, owner=self.request.user)
        return ShareLink.objects.filter(tree=tree)

    def perform_create(self, serializer):
        tree_id = self.kwargs['tree_id']
        tree = get_object_or_404(Tree, id=tree_id, owner=self.request.user)
        
        # Générer un token unique
        token = secrets.token_urlsafe(32)
        
        serializer.save(
            tree=tree,
            created_by=self.request.user,
            token=token
        )

class ShareLinkDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ShareLinkSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        tree_id = self.kwargs['tree_id']
        tree = get_object_or_404(Tree, id=tree_id, owner=self.request.user)
        return ShareLink.objects.filter(tree=tree)

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def use_share_link(request):
    """Utiliser un lien de partage pour accéder à un arbre"""
    token = request.data.get('token')
    
    if not token:
        return Response({'error': 'Token requis'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        share_link = ShareLink.objects.get(token=token)
    except ShareLink.DoesNotExist:
        return Response({'error': 'Lien invalide'}, status=status.HTTP_404_NOT_FOUND)
    
    if not share_link.is_valid:
        return Response({'error': 'Lien expiré ou inactif'}, status=status.HTTP_400_BAD_REQUEST)
    
    # Créer ou mettre à jour la permission
    permission, created = Permission.objects.get_or_create(
        tree=share_link.tree,
        user=request.user,
        defaults={
            'role': share_link.role,
            'granted_by': share_link.created_by
        }
    )
    
    if not created:
        permission.role = share_link.role
        permission.is_active = True
        permission.save()
    
    # Incrémenter le compteur d'utilisation
    share_link.uses_count += 1
    share_link.save()
    
    return Response({
        'message': 'Accès accordé',
        'tree': {
            'id': share_link.tree.id,
            'name': share_link.tree.name
        },
        'role': permission.role
    })

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def my_permissions(request):
    """Liste des permissions de l'utilisateur connecté"""
    permissions_list = Permission.objects.filter(
        user=request.user,
        is_active=True
    ).select_related('tree', 'granted_by')
    
    serializer = PermissionSerializer(permissions_list, many=True)
    return Response(serializer.data)