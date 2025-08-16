from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.contrib.postgres.search import SearchVector
from .models import Person

@receiver(post_save, sender=Person)
def update_search_vector(sender, instance, **kwargs):
    """Met à jour le vecteur de recherche après sauvegarde"""
    Person.objects.filter(pk=instance.pk).update(
        search_vector=SearchVector('first_name', 'last_name', 'maiden_name', 
                                 'biography', 'birth_place', 'death_place', 'occupation')
    )