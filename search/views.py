from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.contrib.postgres.search import SearchVector, SearchQuery, SearchRank
from django.db.models import Q
from genealogy.models import Tree, Person
from genealogy.serializers import PersonSerializer, TreeSerializer

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def global_search(request):
    """Recherche globale dans les arbres et personnes accessibles"""
    query = request.GET.get('q', '').strip()
    if not query:
        return Response({'error': 'Paramètre de recherche requis'}, status=400)

    user = request.user
    
    # Arbres accessibles
    accessible_trees = Tree.objects.filter(
        Q(owner=user) | Q(permissions__user=user)
    ).distinct()

    # Recherche dans les arbres
    trees = accessible_trees.filter(
        Q(name__icontains=query) | Q(description__icontains=query)
    )[:10]

    # Recherche full-text dans les personnes
    search_query = SearchQuery(query, config='french')
    search_vector = SearchVector(
        'first_name', 'last_name', 'maiden_name', 
        'biography', 'birth_place', 'death_place', 'occupation',
        config='french'
    )

    persons = Person.objects.filter(
        tree__in=accessible_trees
    ).annotate(
        search=search_vector,
        rank=SearchRank(search_vector, search_query)
    ).filter(
        Q(search=search_query) |
        Q(first_name__icontains=query) |
        Q(last_name__icontains=query) |
        Q(maiden_name__icontains=query)
    ).order_by('-rank', 'last_name', 'first_name')[:20]

    return Response({
        'query': query,
        'trees': TreeSerializer(trees, many=True).data,
        'persons': PersonSerializer(persons, many=True).data,
        'total_results': len(trees) + len(persons)
    })

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def search_persons(request):
    """Recherche avancée de personnes"""
    user = request.user
    accessible_trees = Tree.objects.filter(
        Q(owner=user) | Q(permissions__user=user)
    ).distinct()

    queryset = Person.objects.filter(tree__in=accessible_trees)

    # Filtres
    query = request.GET.get('q', '').strip()
    tree_id = request.GET.get('tree_id')
    gender = request.GET.get('gender')
    birth_year_from = request.GET.get('birth_year_from')
    birth_year_to = request.GET.get('birth_year_to')
    birth_place = request.GET.get('birth_place', '').strip()
    is_living = request.GET.get('is_living')

    if query:
        search_query = SearchQuery(query, config='french')
        search_vector = SearchVector(
            'first_name', 'last_name', 'maiden_name', 
            'biography', 'birth_place', 'death_place', 'occupation',
            config='french'
        )
        queryset = queryset.annotate(
            search=search_vector,
            rank=SearchRank(search_vector, search_query)
        ).filter(
            Q(search=search_query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(maiden_name__icontains=query)
        ).order_by('-rank', 'last_name', 'first_name')

    if tree_id:
        queryset = queryset.filter(tree_id=tree_id)

    if gender:
        queryset = queryset.filter(gender=gender)

    if birth_year_from:
        queryset = queryset.filter(birth_date__year__gte=birth_year_from)

    if birth_year_to:
        queryset = queryset.filter(birth_date__year__lte=birth_year_to)

    if birth_place:
        queryset = queryset.filter(birth_place__icontains=birth_place)

    if is_living is not None:
        is_living_bool = is_living.lower() in ['true', '1', 'yes']
        queryset = queryset.filter(is_living=is_living_bool)

    # Pagination
    page_size = min(int(request.GET.get('page_size', 20)), 100)
    page = int(request.GET.get('page', 1))
    start = (page - 1) * page_size
    end = start + page_size

    total = queryset.count()
    persons = queryset[start:end]

    return Response({
        'results': PersonSerializer(persons, many=True).data,
        'total': total,
        'page': page,
        'page_size': page_size,
        'has_next': end < total,
        'has_previous': page > 1
    })

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def search_suggestions(request):
    """Suggestions de recherche basées sur les données existantes"""
    user = request.user
    accessible_trees = Tree.objects.filter(
        Q(owner=user) | Q(permissions__user=user)
    ).distinct()

    query = request.GET.get('q', '').strip()
    if not query or len(query) < 2:
        return Response({'suggestions': []})

    # Suggestions de noms
    persons = Person.objects.filter(
        tree__in=accessible_trees
    ).filter(
        Q(first_name__istartswith=query) |
        Q(last_name__istartswith=query) |
        Q(maiden_name__istartswith=query)
    ).values('first_name', 'last_name', 'maiden_name').distinct()[:10]

    suggestions = []
    for person in persons:
        if person['first_name'].lower().startswith(query.lower()):
            suggestions.append(person['first_name'])
        if person['last_name'].lower().startswith(query.lower()):
            suggestions.append(person['last_name'])
        if person['maiden_name'] and person['maiden_name'].lower().startswith(query.lower()):
            suggestions.append(person['maiden_name'])

    # Suggestions de lieux
    places = Person.objects.filter(
        tree__in=accessible_trees
    ).filter(
        Q(birth_place__istartswith=query) |
        Q(death_place__istartswith=query)
    ).values_list('birth_place', 'death_place', flat=False).distinct()[:5]

    for birth_place, death_place in places:
        if birth_place and birth_place.lower().startswith(query.lower()):
            suggestions.append(birth_place)
        if death_place and death_place.lower().startswith(query.lower()):
            suggestions.append(death_place)

    # Supprimer les doublons et limiter
    suggestions = list(set(suggestions))[:10]

    return Response({'suggestions': suggestions})