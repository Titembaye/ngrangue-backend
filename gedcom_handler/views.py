from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.db.models import Q
from genealogy.models import Tree, Person, Relationship
from .parser import GedcomParser
from .exporter import GedcomExporter
import tempfile
import os

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def import_gedcom(request):
    """Import d'un fichier GEDCOM"""
    if 'file' not in request.FILES:
        return Response({'error': 'Fichier GEDCOM requis'}, status=400)

    gedcom_file = request.FILES['file']
    tree_name = request.data.get('tree_name', f'Import GEDCOM - {gedcom_file.name}')
    
    # Vérifier l'extension du fichier
    if not gedcom_file.name.lower().endswith('.ged'):
        return Response({'error': 'Le fichier doit avoir l\'extension .ged'}, status=400)

    try:
        # Créer un fichier temporaire
        with tempfile.NamedTemporaryFile(delete=False, suffix='.ged') as temp_file:
            for chunk in gedcom_file.chunks():
                temp_file.write(chunk)
            temp_file_path = temp_file.name

        # Parser le fichier GEDCOM
        parser = GedcomParser()
        result = parser.parse_file(temp_file_path, request.user, tree_name)
        
        # Nettoyer le fichier temporaire
        os.unlink(temp_file_path)
        
        return Response({
            'message': 'Import réussi',
            'tree_id': result['tree'].id,
            'tree_name': result['tree'].name,
            'persons_created': result['persons_created'],
            'relationships_created': result['relationships_created'],
            'warnings': result.get('warnings', [])
        })

    except Exception as e:
        # Nettoyer le fichier temporaire en cas d'erreur
        if 'temp_file_path' in locals():
            try:
                os.unlink(temp_file_path)
            except:
                pass
        
        return Response({'error': f'Erreur lors de l\'import: {str(e)}'}, status=500)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_gedcom(request, tree_id):
    """Export d'un arbre en format GEDCOM"""
    user = request.user
    
    try:
        tree = Tree.objects.get(
            id=tree_id,
            **{f"{Q(owner=user) | Q(permissions__user=user)}": True}
        )
    except Tree.DoesNotExist:
        return Response({'error': 'Arbre non trouvé'}, status=404)

    try:
        exporter = GedcomExporter()
        gedcom_content = exporter.export_tree(tree)
        
        # Créer la réponse HTTP avec le contenu GEDCOM
        response = HttpResponse(gedcom_content, content_type='text/plain; charset=utf-8')
        filename = f"{tree.name.replace(' ', '_')}.ged"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response

    except Exception as e:
        return Response({'error': f'Erreur lors de l\'export: {str(e)}'}, status=500)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def validate_gedcom(request):
    """Validation d'un fichier GEDCOM avant import"""
    if 'file' not in request.FILES:
        return Response({'error': 'Fichier GEDCOM requis'}, status=400)

    gedcom_file = request.FILES['file']
    
    if not gedcom_file.name.lower().endswith('.ged'):
        return Response({'error': 'Le fichier doit avoir l\'extension .ged'}, status=400)

    try:
        # Créer un fichier temporaire
        with tempfile.NamedTemporaryFile(delete=False, suffix='.ged') as temp_file:
            for chunk in gedcom_file.chunks():
                temp_file.write(chunk)
            temp_file_path = temp_file.name

        # Valider le fichier GEDCOM
        parser = GedcomParser()
        validation_result = parser.validate_file(temp_file_path)
        
        # Nettoyer le fichier temporaire
        os.unlink(temp_file_path)
        
        return Response(validation_result)

    except Exception as e:
        # Nettoyer le fichier temporaire en cas d'erreur
        if 'temp_file_path' in locals():
            try:
                os.unlink(temp_file_path)
            except:
                pass
        
        return Response({'error': f'Erreur lors de la validation: {str(e)}'}, status=500)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def gedcom_info(request):
    """Informations sur le support GEDCOM"""
    return Response({
        'supported_version': '5.5.1',
        'supported_tags': [
            'INDI', 'FAM', 'NAME', 'SEX', 'BIRT', 'DEAT', 'MARR', 'DIV',
            'DATE', 'PLAC', 'NOTE', 'SOUR', 'OBJE', 'HUSB', 'WIFE', 'CHIL'
        ],
        'max_file_size': '10MB',
        'supported_encodings': ['UTF-8', 'ANSI', 'ASCII'],
        'limitations': [
            'Les sources et citations ne sont pas importées',
            'Les objets multimédias ne sont pas importés',
            'Seules les relations parent-enfant et conjoint sont supportées'
        ]
    })