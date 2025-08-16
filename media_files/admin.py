from django.contrib import admin
from .models import Media, MediaTag, MediaTagAssignment

@admin.register(Media)
class MediaAdmin(admin.ModelAdmin):
    list_display = ('title', 'person', 'file_type', 'uploaded_by', 'uploaded_at')
    list_filter = ('file_type', 'uploaded_at', 'date_taken')
    search_fields = ('title', 'description', 'person__first_name', 'person__last_name')
    readonly_fields = ('uploaded_at', 'file_size', 'mime_type')

@admin.register(MediaTag)
class MediaTagAdmin(admin.ModelAdmin):
    list_display = ('name', 'color', 'created_at')
    search_fields = ('name',)

@admin.register(MediaTagAssignment)
class MediaTagAssignmentAdmin(admin.ModelAdmin):
    list_display = ('media', 'tag', 'assigned_by', 'assigned_at')
    list_filter = ('tag', 'assigned_at')
    search_fields = ('media__title', 'tag__name')