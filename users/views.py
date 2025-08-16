from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from .models import User
from .serializers import UserSerializer, UserUpdateSerializer

class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserUpdateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

    def get_serializer_class(self):
        if self.request.method == 'GET':
            return UserSerializer
        return UserUpdateSerializer

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def user_stats(request):
    """Statistiques de l'utilisateur"""
    user = request.user
    from genealogy.models import Tree, Person
    
    trees_count = Tree.objects.filter(owner=user).count()
    persons_count = Person.objects.filter(tree__owner=user).count()
    
    return Response({
        'trees_count': trees_count,
        'persons_count': persons_count,
        'member_since': user.created_at,
    })