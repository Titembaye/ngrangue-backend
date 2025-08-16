from django.urls import path
from . import views

urlpatterns = [
    path('import/', views.import_gedcom, name='import-gedcom'),
    path('export/<int:tree_id>/', views.export_gedcom, name='export-gedcom'),
    path('validate/', views.validate_gedcom, name='validate-gedcom'),
    path('info/', views.gedcom_info, name='gedcom-info'),
]