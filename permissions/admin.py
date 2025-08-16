from django.contrib import admin
from .models import Permission, ShareLink

@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ('user', 'tree', 'role', 'granted_by', 'is_active', 'created_at')
    list_filter = ('role', 'is_active', 'created_at')
    search_fields = ('user__email', 'tree__name', 'granted_by__email')
    readonly_fields = ('created_at',)

@admin.register(ShareLink)
class ShareLinkAdmin(admin.ModelAdmin):
    list_display = ('tree', 'role', 'created_by', 'is_active', 'uses_count', 'created_at')
    list_filter = ('role', 'is_active', 'created_at')
    search_fields = ('tree__name', 'created_by__email', 'token')
    readonly_fields = ('token', 'uses_count', 'created_at')