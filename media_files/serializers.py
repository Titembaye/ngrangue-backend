from rest_framework import serializers
from .models import Media, MediaTag, MediaTagAssignment

class MediaTagSerializer(serializers.ModelSerializer):
    class Meta:
        model = MediaTag
        fields = ['id', 'name', 'color', 'created_at']
        read_only_fields = ['id', 'created_at']

class MediaSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source='uploaded_by.full_name', read_only=True)
    person_name = serializers.CharField(source='person.full_name', read_only=True)
    file_size_human = serializers.ReadOnlyField()
    file_extension = serializers.ReadOnlyField()
    tags = MediaTagSerializer(source='tags.tag', many=True, read_only=True)

    class Meta:
        model = Media
        fields = ['id', 'person', 'person_name', 'file', 'file_type', 'title', 
                 'description', 'date_taken', 'location', 'uploaded_by', 
                 'uploaded_by_name', 'uploaded_at', 'file_size', 'file_size_human',
                 'mime_type', 'file_extension', 'tags']
        read_only_fields = ['id', 'uploaded_by', 'uploaded_at', 'file_size', 'mime_type']

class MediaCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Media
        fields = ['person', 'file', 'file_type', 'title', 'description', 
                 'date_taken', 'location']

class MediaTagAssignmentSerializer(serializers.ModelSerializer):
    tag_name = serializers.CharField(source='tag.name', read_only=True)
    tag_color = serializers.CharField(source='tag.color', read_only=True)
    assigned_by_name = serializers.CharField(source='assigned_by.full_name', read_only=True)

    class Meta:
        model = MediaTagAssignment
        fields = ['id', 'media', 'tag', 'tag_name', 'tag_color', 
                 'assigned_by', 'assigned_by_name', 'assigned_at']
        read_only_fields = ['id', 'assigned_by', 'assigned_at']