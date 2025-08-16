from django.db import models
from django.conf import settings
import os

def get_upload_path(instance, filename):
    """Génère le chemin de téléchargement pour les fichiers"""
    return f'genealogy/{instance.person.tree.id}/persons/{instance.person.id}/{filename}'

class Media(models.Model):
    FILE_TYPES = [
        ('photo', 'Photo'),
        ('document', 'Document'),
        ('audio', 'Audio'),
        ('video', 'Vidéo'),
    ]

    person = models.ForeignKey('genealogy.Person', on_delete=models.CASCADE, related_name='media')
    file = models.FileField(upload_to=get_upload_path)
    file_type = models.CharField(max_length=20, choices=FILE_TYPES)
    title = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    date_taken = models.DateField(null=True, blank=True, help_text="Date de prise de la photo/document")
    location = models.CharField(max_length=255, blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    file_size = models.IntegerField(null=True, blank=True)  # en bytes
    mime_type = models.CharField(max_length=100, blank=True)

    class Meta:
        verbose_name = "Média"
        verbose_name_plural = "Médias"
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.title or self.file.name} - {self.person.full_name}"

    @property
    def file_size_human(self):
        """Taille du fichier en format lisible"""
        if not self.file_size:
            return "Inconnue"
        
        for unit in ['B', 'KB', 'MB', 'GB']:
            if self.file_size < 1024.0:
                return f"{self.file_size:.1f} {unit}"
            self.file_size /= 1024.0
        return f"{self.file_size:.1f} TB"

    @property
    def file_extension(self):
        """Extension du fichier"""
        return os.path.splitext(self.file.name)[1].lower()

    def save(self, *args, **kwargs):
        if self.file:
            self.file_size = self.file.size
            
            # Déterminer le type MIME basique
            ext = self.file_extension
            if ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']:
                self.mime_type = f'image/{ext[1:]}'
                if not self.file_type:
                    self.file_type = 'photo'
            elif ext in ['.pdf', '.doc', '.docx', '.txt']:
                self.mime_type = f'application/{ext[1:]}'
                if not self.file_type:
                    self.file_type = 'document'
            elif ext in ['.mp3', '.wav', '.ogg']:
                self.mime_type = f'audio/{ext[1:]}'
                if not self.file_type:
                    self.file_type = 'audio'
            elif ext in ['.mp4', '.avi', '.mov']:
                self.mime_type = f'video/{ext[1:]}'
                if not self.file_type:
                    self.file_type = 'video'
        
        super().save(*args, **kwargs)

class MediaTag(models.Model):
    """Tags pour organiser les médias"""
    name = models.CharField(max_length=50, unique=True)
    color = models.CharField(max_length=7, default='#3B82F6')  # Couleur hex
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Tag média"
        verbose_name_plural = "Tags médias"
        ordering = ['name']

    def __str__(self):
        return self.name

class MediaTagAssignment(models.Model):
    """Association entre médias et tags"""
    media = models.ForeignKey(Media, on_delete=models.CASCADE, related_name='tags')
    tag = models.ForeignKey(MediaTag, on_delete=models.CASCADE, related_name='media_assignments')
    assigned_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Attribution de tag"
        verbose_name_plural = "Attributions de tags"
        unique_together = ('media', 'tag')

    def __str__(self):
        return f"{self.media.title} - {self.tag.name}"