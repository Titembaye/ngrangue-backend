from gedcom.element.individual import IndividualElement
from gedcom.element.family import FamilyElement
from gedcom.parser import Parser
from genealogy.models import Tree, Person, Relationship
from datetime import datetime
import re

class GedcomParser:
    def __init__(self):
        self.warnings = []
        self.person_mapping = {}  # Mapping GEDCOM ID -> Person object
        
    def parse_file(self, file_path, user, tree_name):
        """Parse un fichier GEDCOM et crée l'arbre généalogique"""
        self.warnings = []
        self.person_mapping = {}
        
        # Créer l'arbre
        tree = Tree.objects.create(
            owner=user,
            name=tree_name,
            description=f"Importé depuis un fichier GEDCOM le {datetime.now().strftime('%d/%m/%Y')}"
        )
        
        # Parser le fichier GEDCOM
        gedcom_parser = Parser()
        gedcom_parser.parse_file(file_path)
        root_elements = gedcom_parser.get_root_child_elements()
        
        persons_created = 0
        relationships_created = 0
        
        # Première passe : créer toutes les personnes
        for element in root_elements:
            if isinstance(element, IndividualElement):
                person = self._create_person_from_individual(element, tree)
                if person:
                    persons_created += 1
                    self.person_mapping[element.get_pointer()] = person
        
        # Deuxième passe : créer les relations familiales
        for element in root_elements:
            if isinstance(element, FamilyElement):
                relations_count = self._create_relationships_from_family(element, tree)
                relationships_created += relations_count
        
        return {
            'tree': tree,
            'persons_created': persons_created,
            'relationships_created': relationships_created,
            'warnings': self.warnings
        }
    
    def _create_person_from_individual(self, individual, tree):
        """Crée une personne à partir d'un élément GEDCOM Individual"""
        try:
            # Nom
            name_element = individual.get_name()
            if name_element:
                full_name = name_element.get_value()
                first_name, last_name = self._parse_name(full_name)
            else:
                first_name = "Prénom inconnu"
                last_name = "Nom inconnu"
                self.warnings.append(f"Nom manquant pour l'individu {individual.get_pointer()}")
            
            # Genre
            gender = 'U'  # Par défaut : non spécifié
            sex_element = individual.get_sex()
            if sex_element:
                sex_value = sex_element.get_value().upper()
                if sex_value == 'M':
                    gender = 'M'
                elif sex_value == 'F':
                    gender = 'F'
            
            # Dates et lieux de naissance
            birth_date = None
            birth_place = ''
            birth_element = individual.get_birth()
            if birth_element:
                birth_date = self._parse_date(birth_element.get_date())
                birth_place = birth_element.get_place() or ''
            
            # Dates et lieux de décès
            death_date = None
            death_place = ''
            is_living = True
            death_element = individual.get_death()
            if death_element:
                death_date = self._parse_date(death_element.get_date())
                death_place = death_element.get_place() or ''
                is_living = False
            
            # Créer la personne
            person = Person.objects.create(
                tree=tree,
                first_name=first_name,
                last_name=last_name,
                gender=gender,
                birth_date=birth_date,
                birth_place=birth_place,
                death_date=death_date,
                death_place=death_place,
                is_living=is_living
            )
            
            return person
            
        except Exception as e:
            self.warnings.append(f"Erreur lors de la création de la personne {individual.get_pointer()}: {str(e)}")
            return None
    
    def _create_relationships_from_family(self, family, tree):
        """Crée les relations à partir d'un élément GEDCOM Family"""
        relationships_created = 0
        
        try:
            # Récupérer les conjoints
            husband_element = family.get_husband()
            wife_element = family.get_wife()
            
            husband = None
            wife = None
            
            if husband_element:
                husband_id = husband_element.get_pointer()
                husband = self.person_mapping.get(husband_id)
            
            if wife_element:
                wife_id = wife_element.get_pointer()
                wife = self.person_mapping.get(wife_id)
            
            # Créer la relation de mariage
            if husband and wife:
                marriage_date = None
                marriage_element = family.get_marriage()
                if marriage_element:
                    marriage_date = self._parse_date(marriage_element.get_date())
                
                relationship, created = Relationship.objects.get_or_create(
                    tree=tree,
                    person1=husband,
                    person2=wife,
                    relationship_type='spouse',
                    defaults={'start_date': marriage_date}
                )
                if created:
                    relationships_created += 1
            
            # Récupérer les enfants
            children = family.get_children()
            
            # Créer les relations parent-enfant
            for child_element in children:
                child_id = child_element.get_pointer()
                child = self.person_mapping.get(child_id)
                
                if child:
                    # Relation avec le père
                    if husband:
                        relationship, created = Relationship.objects.get_or_create(
                            tree=tree,
                            person1=husband,
                            person2=child,
                            relationship_type='parent'
                        )
                        if created:
                            relationships_created += 1
                    
                    # Relation avec la mère
                    if wife:
                        relationship, created = Relationship.objects.get_or_create(
                            tree=tree,
                            person1=wife,
                            person2=child,
                            relationship_type='parent'
                        )
                        if created:
                            relationships_created += 1
        
        except Exception as e:
            self.warnings.append(f"Erreur lors de la création des relations pour la famille {family.get_pointer()}: {str(e)}")
        
        return relationships_created
    
    def _parse_name(self, full_name):
        """Parse un nom GEDCOM (format: Prénom /NOM DE FAMILLE/)"""
        if not full_name:
            return "Prénom inconnu", "Nom inconnu"
        
        # Format GEDCOM standard : "Prénom /NOM DE FAMILLE/"
        match = re.match(r'^(.+?)\s*/(.+?)/$', full_name.strip())
        if match:
            first_name = match.group(1).strip()
            last_name = match.group(2).strip()
        else:
            # Fallback : diviser par espace
            parts = full_name.strip().split()
            if len(parts) >= 2:
                first_name = parts[0]
                last_name = ' '.join(parts[1:])
            else:
                first_name = full_name.strip()
                last_name = "Nom inconnu"
        
        return first_name or "Prénom inconnu", last_name or "Nom inconnu"
    
    def _parse_date(self, date_string):
        """Parse une date GEDCOM et retourne un objet date Python"""
        if not date_string:
            return None
        
        # Nettoyer la chaîne de date
        date_string = date_string.strip().upper()
        
        # Supprimer les préfixes courants
        prefixes = ['ABT', 'ABOUT', 'EST', 'CAL', 'BEF', 'AFT', 'BET']
        for prefix in prefixes:
            if date_string.startswith(prefix):
                date_string = date_string[len(prefix):].strip()
                break
        
        # Formats de date courants
        date_formats = [
            '%d %b %Y',    # 01 JAN 1900
            '%b %Y',       # JAN 1900
            '%Y',          # 1900
            '%d/%m/%Y',    # 01/01/1900
            '%d-%m-%Y',    # 01-01-1900
        ]
        
        # Mapping des mois en anglais
        month_mapping = {
            'JAN': 'Jan', 'FEB': 'Feb', 'MAR': 'Mar', 'APR': 'Apr',
            'MAY': 'May', 'JUN': 'Jun', 'JUL': 'Jul', 'AUG': 'Aug',
            'SEP': 'Sep', 'OCT': 'Oct', 'NOV': 'Nov', 'DEC': 'Dec'
        }
        
        # Remplacer les mois GEDCOM par les mois Python
        for gedcom_month, python_month in month_mapping.items():
            date_string = date_string.replace(gedcom_month, python_month)
        
        # Essayer de parser avec différents formats
        for date_format in date_formats:
            try:
                return datetime.strptime(date_string, date_format).date()
            except ValueError:
                continue
        
        # Si aucun format ne fonctionne, essayer d'extraire au moins l'année
        year_match = re.search(r'\b(\d{4})\b', date_string)
        if year_match:
            try:
                year = int(year_match.group(1))
                return datetime(year, 1, 1).date()
            except ValueError:
                pass
        
        return None
    
    def validate_file(self, file_path):
        """Valide un fichier GEDCOM sans l'importer"""
        try:
            gedcom_parser = Parser()
            gedcom_parser.parse_file(file_path)
            root_elements = gedcom_parser.get_root_child_elements()
            
            individuals_count = 0
            families_count = 0
            errors = []
            warnings = []
            
            for element in root_elements:
                if isinstance(element, IndividualElement):
                    individuals_count += 1
                    # Vérifier si la personne a un nom
                    if not element.get_name():
                        warnings.append(f"Individu {element.get_pointer()} sans nom")
                
                elif isinstance(element, FamilyElement):
                    families_count += 1
            
            return {
                'valid': True,
                'individuals_count': individuals_count,
                'families_count': families_count,
                'errors': errors,
                'warnings': warnings
            }
            
        except Exception as e:
            return {
                'valid': False,
                'error': str(e),
                'individuals_count': 0,
                'families_count': 0
            }