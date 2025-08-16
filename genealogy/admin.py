from django.contrib import admin
from .models import Tree, Person, Relationship, Event

@admin.register(Tree)
class TreeAdmin(admin.ModelAdmin):
    list_display = ('name', 'owner', 'persons_count', 'is_public', 'created_at')
    list_filter = ('is_public', 'created_at', 'updated_at')
    search_fields = ('name', 'description', 'owner__email')
    readonly_fields = ('created_at', 'updated_at')

@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'tree', 'gender', 'birth_date', 'is_living')
    list_filter = ('gender', 'is_living', 'tree', 'created_at')
    search_fields = ('first_name', 'last_name', 'maiden_name', 'biography')
    readonly_fields = ('created_at', 'updated_at', 'search_vector')
    
    fieldsets = (
        ('Informations personnelles', {
            'fields': ('tree', 'first_name', 'last_name', 'maiden_name', 'gender')
        }),
        ('Dates et lieux', {
            'fields': ('birth_date', 'birth_place', 'death_date', 'death_place', 'is_living')
        }),
        ('Autres informations', {
            'fields': ('occupation', 'biography')
        }),
        ('Métadonnées', {
            'fields': ('created_at', 'updated_at', 'search_vector'),
            'classes': ('collapse',)
        }),
    )

@admin.register(Relationship)
class RelationshipAdmin(admin.ModelAdmin):
    list_display = ('person1', 'relationship_type', 'person2', 'tree', 'created_at')
    list_filter = ('relationship_type', 'tree', 'created_at')
    search_fields = ('person1__first_name', 'person1__last_name', 
                    'person2__first_name', 'person2__last_name')

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('person', 'event_type', 'date', 'place')
    list_filter = ('event_type', 'date', 'created_at')
    search_fields = ('person__first_name', 'person__last_name', 'description', 'place')