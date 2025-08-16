from rest_framework import generics, permissions, status, filters
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q
from genealogy.models import Tree, Person
from .models import Media, MediaTag, MediaTagAssignment
from .serializers import (
    MediaSerializer, MediaCreateSerializer, MediaTagSerializer, 
    MediaTagAssignmentSerializer
)

class MediaListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['file_type', 'person', 'person__tree']
    search_fields = ['title', 'description', 'location']
    ordering_fields = ['uploaded_at', 'date_taken', 'title']
    ordering = ['-uploaded_at']

    def get_queryset(self):
        user = self.request.user
        # Médias des arbres accessibles
        accessible_trees = Tree.objects.filter(
            Q(owner=user) | Q(permissions__user=user)
        ).distinct()
        return Media.objects.filter(person__tree__in=accessible_trees)

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return MediaCreateSerializer
        return MediaSerializer

    def perform_create(self, serializer):
        serializer.save(uploaded_by=self.request.user)

class MediaDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = MediaSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        accessible_trees = Tree.objects.filter(
            Q(owner=user) | Q(permissions__user=user)
        ).distinct()
        return Media.objects.filter(person__tree__in=accessible_trees)

class MediaTagListCreateView(generics.ListCreateAPIView):
    queryset = MediaTag.objects.all()
    serializer_class = MediaTagSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name']
    ordering = ['name']

class MediaTagDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = MediaTag.objects.all()
    serializer_class = MediaTagSerializer
    permission_classes = [permissions.IsAuthenticated]

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def assign_tag_to_media(request, media_id):
    """Assigner un tag à un média"""
    try:
        # Vérifier l'accès au média
        user = request.user
        accessible_trees = Tree.objects.filter(
            Q(owner=user) | Q(permissions__user=user)
        ).distinct()
        media = Media.objects.get(id=media_id, person__tree__in=accessible_trees)
    except Media.DoesNotExist:
        return Response({'error': 'Média non trouvé'}, status=status.HTTP_404_NOT_FOUND)

    tag_id = request.data.get('tag_id')
    if not tag_id:
        return Response({'error': 'tag_id requis'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        tag = MediaTag.objects.get(id=tag_id)
    except MediaTag.DoesNotExist:
        return Response({'error': 'Tag non trouvé'}, status=status.HTTP_404_NOT_FOUND)

    # Créer l'assignation
    assignment, created = MediaTagAssignment.objects.get_or_create(
        media=media,
        tag=tag,
        defaults={'assigned_by': request.user}
    )

    if created:
        serializer = MediaTagAssignmentSerializer(assignment)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    else:
        return Response({'message': 'Tag déjà assigné'}, status=status.HTTP_200_OK)

@api_view(['DELETE'])
@permission_classes([permissions.IsAuthenticated])
def remove_tag_from_media(request, media_id, tag_id):
    """Retirer un tag d'un média"""
    try:
        user = request.user
        accessible_trees = Tree.objects.filter(
            Q(owner=user) | Q(permissions__user=user)
        ).distinct()
        
        assignment = MediaTagAssignment.objects.get(
            media_id=media_id,
            tag_id=tag_id,
            media__person__tree__in=accessible_trees
        )
        assignment.delete()
        return Response({'message': 'Tag retiré'}, status=status.HTTP_204_NO_CONTENT)
    except MediaTagAssignment.DoesNotExist:
        return Response({'error': 'Attribution non trouvée'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def person_media(request, person_id):
    """Récupérer tous les médias d'une personne"""
    try:
        user = request.user
        accessible_trees = Tree.objects.filter(
            Q(owner=user) | Q(permissions__user=user)
        ).distinct()
        
        person = Person.objects.get(id=person_id, tree__in=accessible_trees)
        media_list = Media.objects.filter(person=person).order_by('-uploaded_at')
        
        serializer = MediaSerializer(media_list, many=True)
        return Response(serializer.data)
    except Person.DoesNotExist:
        return Response({'error': 'Personne non trouvée'}, status=status.HTTP_404_NOT_FOUND)