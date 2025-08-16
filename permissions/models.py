from django.db import models
from django.conf import settings

class Permission(models.Model):
    ROLE_CHOICES = [
        ('read', 'Lecture'),
        ('write', 'Écriture'),
        ('admin', 'Administration'),
    ]

    tree = models.ForeignKey('genealogy.Tree', on_delete=models.CASCADE, related_name='permissions')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tree_permissions')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='granted_permissions'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Permission"
        verbose_name_plural = "Permissions"
        unique_together = ('tree', 'user')

    def __str__(self):
        return f"{self.user.full_name} - {self.get_role_display()} sur {self.tree.name}"

    @property
    def is_expired(self):
        if not self.expires_at:
            return False
        from django.utils import timezone
        return timezone.now() > self.expires_at

class ShareLink(models.Model):
    tree = models.ForeignKey('genealogy.Tree', on_delete=models.CASCADE, related_name='share_links')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    token = models.CharField(max_length=64, unique=True)
    role = models.CharField(max_length=20, choices=Permission.ROLE_CHOICES, default='read')
    expires_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    max_uses = models.IntegerField(null=True, blank=True)
    uses_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Lien de partage"
        verbose_name_plural = "Liens de partage"

    def __str__(self):
        return f"Lien de partage pour {self.tree.name}"

    @property
    def is_expired(self):
        if not self.expires_at:
            return False
        from django.utils import timezone
        return timezone.now() > self.expires_at

    @property
    def is_max_uses_reached(self):
        if not self.max_uses:
            return False
        return self.uses_count >= self.max_uses

    @property
    def is_valid(self):
        return (self.is_active and 
                not self.is_expired and 
                not self.is_max_uses_reached)