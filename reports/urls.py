from django.urls import path
from . import views

urlpatterns = [
    path('trees/<int:tree_id>/statistics/', views.tree_statistics, name='tree-statistics'),
    path('persons/<int:person_id>/ancestry/', views.person_ancestry, name='person-ancestry'),
    path('persons/<int:person_id>/descendants/', views.person_descendants, name='person-descendants'),
    path('generate-pdf/', views.generate_pdf_report, name='generate-pdf-report'),
]