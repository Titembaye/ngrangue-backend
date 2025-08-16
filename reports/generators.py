from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from io import BytesIO
from datetime import datetime
from django.db.models import Count

class PDFReportGenerator:
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self.title_style = ParagraphStyle(
            'CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=18,
            spaceAfter=30,
            alignment=TA_CENTER
        )
        self.heading_style = ParagraphStyle(
            'CustomHeading',
            parent=self.styles['Heading2'],
            fontSize=14,
            spaceAfter=12,
            spaceBefore=20
        )

    def generate_tree_statistics_report(self, tree):
        """Génère un rapport PDF des statistiques d'un arbre"""
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        story = []

        # Titre
        title = Paragraph(f"Statistiques de l'arbre généalogique<br/><b>{tree.name}</b>", self.title_style)
        story.append(title)
        story.append(Spacer(1, 20))

        # Informations générales
        story.append(Paragraph("Informations générales", self.heading_style))
        
        general_data = [
            ['Propriétaire', tree.owner.full_name],
            ['Date de création', tree.created_at.strftime('%d/%m/%Y')],
            ['Description', tree.description or 'Aucune description'],
            ['Nombre de générations', str(tree.generations_count)],
        ]
        
        general_table = Table(general_data, colWidths=[2*inch, 4*inch])
        general_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(general_table)
        story.append(Spacer(1, 20))

        # Statistiques des personnes
        persons = tree.persons.all()
        story.append(Paragraph("Statistiques des personnes", self.heading_style))
        
        person_stats = [
            ['Total des personnes', str(persons.count())],
            ['Personnes vivantes', str(persons.filter(is_living=True).count())],
            ['Personnes décédées', str(persons.filter(is_living=False).count())],
            ['Hommes', str(persons.filter(gender='M').count())],
            ['Femmes', str(persons.filter(gender='F').count())],
            ['Genre non spécifié', str(persons.filter(gender='U').count())],
        ]
        
        person_table = Table(person_stats, colWidths=[3*inch, 2*inch])
        person_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightblue),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(person_table)
        story.append(Spacer(1, 20))

        # Noms de famille les plus fréquents
        story.append(Paragraph("Noms de famille les plus fréquents", self.heading_style))
        
        last_names = persons.values('last_name').annotate(count=Count('last_name')) \
            .order_by('-count')[:10]
        
        if last_names:
            lastname_data = [['Nom de famille', 'Nombre']]
            for item in last_names:
                lastname_data.append([item['last_name'], str(item['count'])])
            
            lastname_table = Table(lastname_data, colWidths=[3*inch, 2*inch])
            lastname_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(lastname_table)
        else:
            story.append(Paragraph("Aucune donnée disponible", self.styles['Normal']))

        # Pied de page
        story.append(Spacer(1, 40))
        footer = Paragraph(
            f"Rapport généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}",
            ParagraphStyle('Footer', parent=self.styles['Normal'], alignment=TA_CENTER, fontSize=8)
        )
        story.append(footer)

        doc.build(story)
        buffer.seek(0)
        return buffer

    def generate_ancestry_report(self, person):
        """Génère un rapport PDF d'ascendance"""
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        story = []

        # Titre
        title = Paragraph(f"Rapport d'ascendance<br/><b>{person.full_name}</b>", self.title_style)
        story.append(title)
        story.append(Spacer(1, 20))

        # Informations de la personne
        story.append(Paragraph("Personne de référence", self.heading_style))
        
        person_info = [
            ['Nom complet', person.full_name],
            ['Date de naissance', person.birth_date.strftime('%d/%m/%Y') if person.birth_date else 'Inconnue'],
            ['Lieu de naissance', person.birth_place or 'Inconnu'],
            ['Date de décès', person.death_date.strftime('%d/%m/%Y') if person.death_date else 'Vivant' if person.is_living else 'Inconnue'],
            ['Arbre généalogique', person.tree.name],
        ]
        
        person_table = Table(person_info, colWidths=[2*inch, 4*inch])
        person_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(person_table)
        story.append(Spacer(1, 20))

        # Ascendance
        def add_ancestors(person, generation=1, max_gen=4):
            if generation > max_gen:
                return
            
            parents = person.get_parents()
            if not parents:
                return
            
            story.append(Paragraph(f"Génération {generation} (Parents)", self.heading_style))
            
            for parent in parents:
                parent_data = [
                    ['Nom', parent.full_name],
                    ['Naissance', parent.birth_date.strftime('%d/%m/%Y') if parent.birth_date else 'Inconnue'],
                    ['Lieu de naissance', parent.birth_place or 'Inconnu'],
                    ['Décès', parent.death_date.strftime('%d/%m/%Y') if parent.death_date else 'Vivant' if parent.is_living else 'Inconnu'],
                ]
                
                parent_table = Table(parent_data, colWidths=[1.5*inch, 4.5*inch])
                parent_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (0, -1), colors.lightblue),
                    ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 0), (-1, -1), 9),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                story.append(parent_table)
                story.append(Spacer(1, 10))
                
                # Récursion pour les générations suivantes
                add_ancestors(parent, generation + 1, max_gen)

        add_ancestors(person)

        # Pied de page
        story.append(Spacer(1, 20))
        footer = Paragraph(
            f"Rapport généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}",
            ParagraphStyle('Footer', parent=self.styles['Normal'], alignment=TA_CENTER, fontSize=8)
        )
        story.append(footer)

        doc.build(story)
        buffer.seek(0)
        return buffer

    def generate_descendants_report(self, person):
        """Génère un rapport PDF de descendance"""
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        story = []

        # Titre
        title = Paragraph(f"Rapport de descendance<br/><b>{person.full_name}</b>", self.title_style)
        story.append(title)
        story.append(Spacer(1, 20))

        # Informations de la personne
        story.append(Paragraph("Personne de référence", self.heading_style))
        
        person_info = [
            ['Nom complet', person.full_name],
            ['Date de naissance', person.birth_date.strftime('%d/%m/%Y') if person.birth_date else 'Inconnue'],
            ['Lieu de naissance', person.birth_place or 'Inconnu'],
            ['Arbre généalogique', person.tree.name],
        ]
        
        person_table = Table(person_info, colWidths=[2*inch, 4*inch])
        person_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(person_table)
        story.append(Spacer(1, 20))

        # Descendance
        def add_descendants(person, generation=1, max_gen=4):
            if generation > max_gen:
                return
            
            children = person.get_children()
            if not children:
                return
            
            story.append(Paragraph(f"Génération {generation} (Enfants)", self.heading_style))
            
            for child in children:
                child_data = [
                    ['Nom', child.full_name],
                    ['Naissance', child.birth_date.strftime('%d/%m/%Y') if child.birth_date else 'Inconnue'],
                    ['Lieu de naissance', child.birth_place or 'Inconnu'],
                    ['Statut', 'Vivant' if child.is_living else 'Décédé'],
                ]
                
                child_table = Table(child_data, colWidths=[1.5*inch, 4.5*inch])
                child_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (0, -1), colors.lightgreen),
                    ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 0), (-1, -1), 9),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                story.append(child_table)
                story.append(Spacer(1, 10))
                
                # Récursion pour les générations suivantes
                add_descendants(child, generation + 1, max_gen)

        add_descendants(person)

        # Pied de page
        story.append(Spacer(1, 20))
        footer = Paragraph(
            f"Rapport généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}",
            ParagraphStyle('Footer', parent=self.styles['Normal'], alignment=TA_CENTER, fontSize=8)
        )
        story.append(footer)

        doc.build(story)
        buffer.seek(0)
        return buffer