from rest_framework import generics, permissions, status, filters
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q
from .models import Tree, Person, Relationship, Event
from .serializers import (
    TreeSerializer, TreeDetailSerializer, PersonSerializer, 
    RelationshipSerializer, EventSerializer
)
from permissions.models import Permission as TreePermission

class TreeListCreateView(generics.ListCreateAPIView):
    serializer_class = TreeSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'created_at', 'updated_at']
    ordering = ['-updated_at']

    def get_queryset(self):
        user = self.request.user
        # Arbres possédés + arbres partagés
        owned_trees = Tree.objects.filter(owner=user)
        shared_trees = Tree.objects.filter(permissions__user=user)
        return (owned_trees | shared_trees).distinct()

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

class TreeDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TreeDetailSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        owned_trees = Tree.objects.filter(owner=user)
        shared_trees = Tree.objects.filter(permissions__user=user)
        return (owned_trees | shared_trees).distinct()

class PersonListCreateView(generics.ListCreateAPIView):
    serializer_class = PersonSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['gender', 'is_living', 'tree']
    search_fields = ['first_name', 'last_name', 'maiden_name', 'biography']
    ordering_fields = ['first_name', 'last_name', 'birth_date']
    ordering = ['last_name', 'first_name']

    def get_queryset(self):
        user = self.request.user
        # Personnes des arbres accessibles
        accessible_trees = Tree.objects.filter(
            Q(owner=user) | Q(permissions__user=user)
        ).distinct()
        return Person.objects.filter(tree__in=accessible_trees)

class PersonDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PersonSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        accessible_trees = Tree.objects.filter(
            Q(owner=user) | Q(permissions__user=user)
        ).distinct()
        return Person.objects.filter(tree__in=accessible_trees)

class RelationshipListCreateView(generics.ListCreateAPIView):
    serializer_class = RelationshipSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['relationship_type', 'tree', 'person1', 'person2']

    def get_queryset(self):
        user = self.request.user
        accessible_trees = Tree.objects.filter(
            Q(owner=user) | Q(permissions__user=user)
        ).distinct()
        return Relationship.objects.filter(tree__in=accessible_trees)

class RelationshipDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = RelationshipSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        accessible_trees = Tree.objects.filter(
            Q(owner=user) | Q(permissions__user=user)
        ).distinct()
        return Relationship.objects.filter(tree__in=accessible_trees)

class EventListCreateView(generics.ListCreateAPIView):
    serializer_class = EventSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['event_type', 'person']
    ordering_fields = ['date', 'created_at']
    ordering = ['date']

    def get_queryset(self):
        user = self.request.user
        accessible_trees = Tree.objects.filter(
            Q(owner=user) | Q(permissions__user=user)
        ).distinct()
        return Event.objects.filter(person__tree__in=accessible_trees)

class EventDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = EventSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        accessible_trees = Tree.objects.filter(
            Q(owner=user) | Q(permissions__user=user)
        ).distinct()
        return Event.objects.filter(person__tree__in=accessible_trees)

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def tree_statistics(request, tree_id):
    """Statistiques d'un arbre généalogique"""
    try:
        tree = Tree.objects.get(
            id=tree_id,
            owner=request.user
        )
    except Tree.DoesNotExist:
        return Response({'error': 'Arbre non trouvé'}, status=status.HTTP_404_NOT_FOUND)

    persons = tree.persons.all()
    
    stats = {
        'total_persons': persons.count(),
        'living_persons': persons.filter(is_living=True).count(),
        'deceased_persons': persons.filter(is_living=False).count(),
        'male_persons': persons.filter(gender='M').count(),
        'female_persons': persons.filter(gender='F').count(),
        'generations': tree.generations_count,
        'relationships_count': tree.relationships.count(),
        'oldest_birth_year': None,
        'newest_birth_year': None,
    }

    # Années de naissance
    birth_dates = persons.filter(birth_date__isnull=False).values_list('birth_date', flat=True)
    if birth_dates:
        birth_years = [date.year for date in birth_dates]
        stats['oldest_birth_year'] = min(birth_years)
        stats['newest_birth_year'] = max(birth_years)

    return Response(stats)