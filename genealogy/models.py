from django.db import models
from django.conf import settings
from django.contrib.postgres.search import SearchVectorField
from django.contrib.postgres.indexes import GinIndex

class Tree(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='trees')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Arbre généalogique"
        verbose_name_plural = "Arbres généalogiques"
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.name} - {self.owner.full_name}"

    @property
    def persons_count(self):
        return self.persons.count()

    @property
    def generations_count(self):
        # Calcul approximatif du nombre de générations
        persons = self.persons.all()
        if not persons:
            return 0
        
        max_generation = 0
        for person in persons:
            generation = person.get_generation_level()
            if generation > max_generation:
                max_generation = generation
        return max_generation + 1

class Person(models.Model):
    GENDER_CHOICES = [
        ('M', 'Masculin'),
        ('F', 'Féminin'),
        ('O', 'Autre'),
        ('U', 'Non spécifié'),
    ]

    tree = models.ForeignKey(Tree, on_delete=models.CASCADE, related_name='persons')
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    maiden_name = models.CharField(max_length=100, blank=True, help_text="Nom de jeune fille")
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, default='U')
    birth_date = models.DateField(null=True, blank=True)
    death_date = models.DateField(null=True, blank=True)
    birth_place = models.CharField(max_length=255, blank=True)
    death_place = models.CharField(max_length=255, blank=True)
    occupation = models.CharField(max_length=255, blank=True)
    biography = models.TextField(blank=True)
    is_living = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Champ de recherche vectorielle
    search_vector = SearchVectorField(null=True)

    class Meta:
        verbose_name = "Personne"
        verbose_name_plural = "Personnes"
        ordering = ['last_name', 'first_name']
        indexes = [
            GinIndex(fields=['search_vector']),
            models.Index(fields=['last_name', 'first_name']),
            models.Index(fields=['birth_date']),
        ]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def full_name(self):
        if self.maiden_name:
            return f"{self.first_name} {self.last_name} (née {self.maiden_name})"
        return f"{self.first_name} {self.last_name}"

    @property
    def age(self):
        if not self.birth_date:
            return None
        
        from datetime import date
        end_date = self.death_date if self.death_date else date.today()
        return end_date.year - self.birth_date.year - (
            (end_date.month, end_date.day) < (self.birth_date.month, self.birth_date.day)
        )

    def get_parents(self):
        return Person.objects.filter(
            relationships_from__person2=self,
            relationships_from__relationship_type='parent'
        )

    def get_children(self):
        return Person.objects.filter(
            relationships_to__person1=self,
            relationships_to__relationship_type='parent'
        )

    def get_spouses(self):
        return Person.objects.filter(
            models.Q(relationships_from__person2=self, relationships_from__relationship_type='spouse') |
            models.Q(relationships_to__person1=self, relationships_to__relationship_type='spouse')
        ).distinct()

    def get_generation_level(self):
        """Calcule le niveau de génération (0 = racine)"""
        parents = self.get_parents()
        if not parents:
            return 0
        return max(parent.get_generation_level() for parent in parents) + 1

class Relationship(models.Model):
    RELATIONSHIP_TYPES = [
        ('parent', 'Parent'),
        ('spouse', 'Conjoint'),
        ('sibling', 'Frère/Sœur'),
    ]

    tree = models.ForeignKey(Tree, on_delete=models.CASCADE, related_name='relationships')
    person1 = models.ForeignKey(Person, on_delete=models.CASCADE, related_name='relationships_from')
    person2 = models.ForeignKey(Person, on_delete=models.CASCADE, related_name='relationships_to')
    relationship_type = models.CharField(max_length=20, choices=RELATIONSHIP_TYPES)
    start_date = models.DateField(null=True, blank=True, help_text="Date de début de la relation")
    end_date = models.DateField(null=True, blank=True, help_text="Date de fin de la relation")
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Relation"
        verbose_name_plural = "Relations"
        unique_together = ('person1', 'person2', 'relationship_type')
        indexes = [
            models.Index(fields=['person1', 'relationship_type']),
            models.Index(fields=['person2', 'relationship_type']),
        ]

    def __str__(self):
        return f"{self.person1} - {self.get_relationship_type_display()} - {self.person2}"

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.person1 == self.person2:
            raise ValidationError("Une personne ne peut pas avoir une relation avec elle-même.")
        
        if self.person1.tree != self.person2.tree:
            raise ValidationError("Les deux personnes doivent appartenir au même arbre.")

class Event(models.Model):
    EVENT_TYPES = [
        ('birth', 'Naissance'),
        ('death', 'Décès'),
        ('marriage', 'Mariage'),
        ('divorce', 'Divorce'),
        ('baptism', 'Baptême'),
        ('graduation', 'Diplôme'),
        ('military', 'Service militaire'),
        ('immigration', 'Immigration'),
        ('other', 'Autre'),
    ]

    person = models.ForeignKey(Person, on_delete=models.CASCADE, related_name='events')
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES)
    date = models.DateField(null=True, blank=True)
    place = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Événement"
        verbose_name_plural = "Événements"
        ordering = ['date']

    def __str__(self):
        return f"{self.person} - {self.get_event_type_display()}"