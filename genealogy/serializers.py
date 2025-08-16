from rest_framework import serializers
from .models import Tree, Person, Relationship, Event

class TreeSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source='owner.full_name', read_only=True)
    persons_count = serializers.ReadOnlyField()
    generations_count = serializers.ReadOnlyField()

    class Meta:
        model = Tree
        fields = ['id', 'name', 'description', 'is_public', 'owner', 'owner_name', 
                 'persons_count', 'generations_count', 'created_at', 'updated_at']
        read_only_fields = ['id', 'owner', 'created_at', 'updated_at']

class EventSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = ['id', 'event_type', 'date', 'place', 'description', 'created_at']
        read_only_fields = ['id', 'created_at']

class PersonSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()
    age = serializers.ReadOnlyField()
    events = EventSerializer(many=True, read_only=True)
    parents = serializers.SerializerMethodField()
    children = serializers.SerializerMethodField()
    spouses = serializers.SerializerMethodField()

    class Meta:
        model = Person
        fields = ['id', 'first_name', 'last_name', 'maiden_name', 'full_name', 
                 'gender', 'birth_date', 'death_date', 'birth_place', 'death_place',
                 'occupation', 'biography', 'is_living', 'age', 'tree', 'events',
                 'parents', 'children', 'spouses', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_parents(self, obj):
        parents = obj.get_parents()
        return [{'id': p.id, 'full_name': p.full_name} for p in parents]

    def get_children(self, obj):
        children = obj.get_children()
        return [{'id': c.id, 'full_name': c.full_name} for c in children]

    def get_spouses(self, obj):
        spouses = obj.get_spouses()
        return [{'id': s.id, 'full_name': s.full_name} for s in spouses]

class PersonSimpleSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()
    
    class Meta:
        model = Person
        fields = ['id', 'first_name', 'last_name', 'full_name', 'birth_date', 'death_date']

class RelationshipSerializer(serializers.ModelSerializer):
    person1_name = serializers.CharField(source='person1.full_name', read_only=True)
    person2_name = serializers.CharField(source='person2.full_name', read_only=True)

    class Meta:
        model = Relationship
        fields = ['id', 'person1', 'person2', 'person1_name', 'person2_name',
                 'relationship_type', 'start_date', 'end_date', 'notes', 'tree', 'created_at']
        read_only_fields = ['id', 'created_at']

    def validate(self, data):
        if data['person1'] == data['person2']:
            raise serializers.ValidationError("Une personne ne peut pas avoir une relation avec elle-même.")
        
        if data['person1'].tree != data['person2'].tree:
            raise serializers.ValidationError("Les deux personnes doivent appartenir au même arbre.")
        
        return data

class TreeDetailSerializer(TreeSerializer):
    persons = PersonSimpleSerializer(many=True, read_only=True)
    relationships = RelationshipSerializer(many=True, read_only=True)

    class Meta(TreeSerializer.Meta):
        fields = TreeSerializer.Meta.fields + ['persons', 'relationships']