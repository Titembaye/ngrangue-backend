from rest_framework import serializers
from .models import Permission, ShareLink

class PermissionSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.full_name', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)
    granted_by_name = serializers.CharField(source='granted_by.full_name', read_only=True)
    tree_name = serializers.CharField(source='tree.name', read_only=True)
    is_expired = serializers.ReadOnlyField()

    class Meta:
        model = Permission
        fields = ['id', 'tree', 'tree_name', 'user', 'user_name', 'user_email', 
                 'role', 'granted_by', 'granted_by_name', 'created_at', 
                 'expires_at', 'is_active', 'is_expired']
        read_only_fields = ['id', 'granted_by', 'created_at']

class ShareLinkSerializer(serializers.ModelSerializer):
    tree_name = serializers.CharField(source='tree.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True)
    is_expired = serializers.ReadOnlyField()
    is_max_uses_reached = serializers.ReadOnlyField()
    is_valid = serializers.ReadOnlyField()

    class Meta:
        model = ShareLink
        fields = ['id', 'tree', 'tree_name', 'token', 'role', 'expires_at', 
                 'is_active', 'max_uses', 'uses_count', 'created_by', 
                 'created_by_name', 'created_at', 'is_expired', 
                 'is_max_uses_reached', 'is_valid']
        read_only_fields = ['id', 'token', 'uses_count', 'created_by', 'created_at']

class CreatePermissionSerializer(serializers.Serializer):
    user_email = serializers.EmailField()
    role = serializers.ChoiceField(choices=Permission.ROLE_CHOICES)
    expires_at = serializers.DateTimeField(required=False)

    def validate_user_email(self, value):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        try:
            user = User.objects.get(email=value)
            return user
        except User.DoesNotExist:
            raise serializers.ValidationError("Aucun utilisateur trouvé avec cette adresse email.")