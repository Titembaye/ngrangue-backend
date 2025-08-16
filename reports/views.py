from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.db.models import Q, Count
from genealogy.models import Tree, Person, Relationship
from .generators import PDFReportGenerator
import json

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def tree_statistics(request, tree_id):
    """Statistiques détaillées d'un arbre"""
    user = request.user
    tree = get_object_or_404(
        Tree,
        id=tree_id,
        **{f"{Q(owner=user) | Q(permissions__user=user)}": True}
    )

    persons = tree.persons.all()
    relationships = tree.relationships.all()

    # Statistiques de base
    stats = {
        'tree_info': {
            'name': tree.name,
            'created_at': tree.created_at,
            'owner': tree.owner.full_name,
        },
        'persons': {
            'total': persons.count(),
            'living': persons.filter(is_living=True).count(),
            'deceased': persons.filter(is_living=False).count(),
            'male': persons.filter(gender='M').count(),
            'female': persons.filter(gender='F').count(),
            'unknown_gender': persons.filter(gender='U').count(),
        },
        'relationships': {
            'total': relationships.count(),
            'parent_child': relationships.filter(relationship_type='parent').count(),
            'marriages': relationships.filter(relationship_type='spouse').count(),
            'siblings': relationships.filter(relationship_type='sibling').count(),
        },
        'generations': tree.generations_count,
    }

    # Statistiques par décennie de naissance
    birth_decades = {}
    for person in persons.filter(birth_date__isnull=False):
        decade = (person.birth_date.year // 10) * 10
        birth_decades[decade] = birth_decades.get(decade, 0) + 1

    stats['birth_decades'] = dict(sorted(birth_decades.items()))

    # Lieux de naissance les plus fréquents
    birth_places = persons.filter(birth_place__isnull=False).exclude(birth_place='') \
        .values('birth_place').annotate(count=Count('birth_place')) \
        .order_by('-count')[:10]
    
    stats['top_birth_places'] = list(birth_places)

    # Noms de famille les plus fréquents
    last_names = persons.values('last_name').annotate(count=Count('last_name')) \
        .order_by('-count')[:10]
    
    stats['top_last_names'] = list(last_names)

    return Response(stats)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def person_ancestry(request, person_id):
    """Rapport d'ascendance d'une personne"""
    user = request.user
    
    try:
        person = Person.objects.get(
            id=person_id,
            tree__in=Tree.objects.filter(Q(owner=user) | Q(permissions__user=user))
        )
    except Person.DoesNotExist:
        return Response({'error': 'Personne non trouvée'}, status=404)

    def get_ancestors(person, generation=1, max_generations=5):
        if generation > max_generations:
            return []
        
        parents = person.get_parents()
        ancestors = []
        
        for parent in parents:
            ancestor_data = {
                'id': parent.id,
                'full_name': parent.full_name,
                'birth_date': parent.birth_date,
                'death_date': parent.death_date,
                'birth_place': parent.birth_place,
                'generation': generation,
                'ancestors': get_ancestors(parent, generation + 1, max_generations)
            }
            ancestors.append(ancestor_data)
        
        return ancestors

    ancestry_data = {
        'person': {
            'id': person.id,
            'full_name': person.full_name,
            'birth_date': person.birth_date,
            'death_date': person.death_date,
            'birth_place': person.birth_place,
        },
        'ancestors': get_ancestors(person),
        'tree': {
            'id': person.tree.id,
            'name': person.tree.name,
        }
    }

    return Response(ancestry_data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def person_descendants(request, person_id):
    """Rapport de descendance d'une personne"""
    user = request.user
    
    try:
        person = Person.objects.get(
            id=person_id,
            tree__in=Tree.objects.filter(Q(owner=user) | Q(permissions__user=user))
        )
    except Person.DoesNotExist:
        return Response({'error': 'Personne non trouvée'}, status=404)

    def get_descendants(person, generation=1, max_generations=5):
        if generation > max_generations:
            return []
        
        children = person.get_children()
        descendants = []
        
        for child in children:
            descendant_data = {
                'id': child.id,
                'full_name': child.full_name,
                'birth_date': child.birth_date,
                'death_date': child.death_date,
                'birth_place': child.birth_place,
                'generation': generation,
                'descendants': get_descendants(child, generation + 1, max_generations)
            }
            descendants.append(descendant_data)
        
        return descendants

    descendants_data = {
        'person': {
            'id': person.id,
            'full_name': person.full_name,
            'birth_date': person.birth_date,
            'death_date': person.death_date,
            'birth_place': person.birth_place,
        },
        'descendants': get_descendants(person),
        'tree': {
            'id': person.tree.id,
            'name': person.tree.name,
        }
    }

    return Response(descendants_data)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def generate_pdf_report(request):
    """Génération de rapport PDF"""
    report_type = request.data.get('type')
    tree_id = request.data.get('tree_id')
    person_id = request.data.get('person_id')
    
    if not report_type:
        return Response({'error': 'Type de rapport requis'}, status=400)

    user = request.user
    
    try:
        if tree_id:
            tree = Tree.objects.get(
                id=tree_id,
                **{f"{Q(owner=user) | Q(permissions__user=user)}": True}
            )
        else:
            tree = None

        if person_id:
            person = Person.objects.get(
                id=person_id,
                tree__in=Tree.objects.filter(Q(owner=user) | Q(permissions__user=user))
            )
        else:
            person = None

        generator = PDFReportGenerator()
        
        if report_type == 'tree_statistics' and tree:
            pdf_buffer = generator.generate_tree_statistics_report(tree)
            filename = f"statistiques_{tree.name.replace(' ', '_')}.pdf"
        elif report_type == 'ancestry' and person:
            pdf_buffer = generator.generate_ancestry_report(person)
            filename = f"ascendance_{person.full_name.replace(' ', '_')}.pdf"
        elif report_type == 'descendants' and person:
            pdf_buffer = generator.generate_descendants_report(person)
            filename = f"descendance_{person.full_name.replace(' ', '_')}.pdf"
        else:
            return Response({'error': 'Paramètres invalides'}, status=400)

        response = HttpResponse(pdf_buffer.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    except (Tree.DoesNotExist, Person.DoesNotExist):
        return Response({'error': 'Ressource non trouvée'}, status=404)
    except Exception as e:
        return Response({'error': f'Erreur lors de la génération: {str(e)}'}, status=500)