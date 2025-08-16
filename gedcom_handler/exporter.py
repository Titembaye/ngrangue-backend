from genealogy.models import Tree, Person, Relationship
from datetime import datetime

class GedcomExporter:
    def __init__(self):
        self.person_ids = {}  # Mapping Person -> GEDCOM ID
        self.family_counter = 1
        
    def export_tree(self, tree):
        """Exporte un arbre généalogique au format GEDCOM"""
        self.person_ids = {}
        self.family_counter = 1
        
        lines = []
        
        # En-tête GEDCOM
        lines.extend(self._generate_header(tree))
        
        # Personnes
        persons = tree.persons.all().order_by('id')
        for i, person in enumerate(persons, 1):
            self.person_ids[person] = f"I{i}"
            lines.extend(self._generate_individual(person))
        
        # Familles (relations)
        families = self._group_relationships_into_families(tree)
        for family_data in families:
            lines.extend(self._generate_family(family_data))
        
        # Fin du fichier
        lines.append("0 TRLR")
        
        return '\n'.join(lines)
    
    def _generate_header(self, tree):
        """Génère l'en-tête GEDCOM"""
        now = datetime.now()
        
        return [
            "0 HEAD",
            "1 SOUR Ngrangue",
            "2 VERS 1.0",
            "2 NAME Ngrangue - Application de généalogie",
            "1 DEST ANY",
            "1 DATE " + now.strftime("%d %b %Y").upper(),
            "2 TIME " + now.strftime("%H:%M:%S"),
            "1 SUBM @SUBM1@",
            "1 FILE " + tree.name.replace(' ', '_') + ".ged",
            "1 GEDC",
            "2 VERS 5.5.1",
            "2 FORM LINEAGE-LINKED",
            "1 CHAR UTF-8",
            "0 @SUBM1@ SUBM",
            "1 NAME " + tree.owner.full_name,
            "1 ADDR",
            "2 EMAIL " + tree.owner.email,
        ]
    
    def _generate_individual(self, person):
        """Génère les données GEDCOM pour une personne"""
        person_id = self.person_ids[person]
        lines = [f"0 @{person_id}@ INDI"]
        
        # Nom
        gedcom_name = f"{person.first_name} /{person.last_name}/"
        lines.append(f"1 NAME {gedcom_name}")
        lines.append(f"2 GIVN {person.first_name}")
        lines.append(f"2 SURN {person.last_name}")
        
        if person.maiden_name:
            lines.append(f"2 _MARNM {person.maiden_name}")
        
        # Genre
        if person.gender in ['M', 'F']:
            lines.append(f"1 SEX {person.gender}")
        
        # Naissance
        if person.birth_date or person.birth_place:
            lines.append("1 BIRT")
            if person.birth_date:
                gedcom_date = self._format_date(person.birth_date)
                lines.append(f"2 DATE {gedcom_date}")
            if person.birth_place:
                lines.append(f"2 PLAC {person.birth_place}")
        
        # Décès
        if person.death_date or person.death_place or not person.is_living:
            lines.append("1 DEAT")
            if person.death_date:
                gedcom_date = self._format_date(person.death_date)
                lines.append(f"2 DATE {gedcom_date}")
            if person.death_place:
                lines.append(f"2 PLAC {person.death_place}")
        
        # Profession
        if person.occupation:
            lines.append(f"1 OCCU {person.occupation}")
        
        # Biographie
        if person.biography:
            # Diviser la biographie en lignes de 248 caractères max
            bio_lines = self._split_text(person.biography, 248)
            lines.append("1 NOTE")
            for i, bio_line in enumerate(bio_lines):
                if i == 0:
                    lines.append(f"2 CONT {bio_line}")
                else:
                    lines.append(f"2 CONC {bio_line}")
        
        return lines
    
    def _group_relationships_into_families(self, tree):
        """Groupe les relations en familles GEDCOM"""
        families = []
        processed_couples = set()
        
        # Récupérer toutes les relations de mariage
        marriages = Relationship.objects.filter(
            tree=tree,
            relationship_type='spouse'
        )
        
        for marriage in marriages:
            couple_key = tuple(sorted([marriage.person1.id, marriage.person2.id]))
            if couple_key in processed_couples:
                continue
            
            processed_couples.add(couple_key)
            
            # Déterminer qui est le mari et qui est la femme
            husband = None
            wife = None
            
            if marriage.person1.gender == 'M':
                husband = marriage.person1
            elif marriage.person1.gender == 'F':
                wife = marriage.person1
            
            if marriage.person2.gender == 'M':
                husband = marriage.person2
            elif marriage.person2.gender == 'F':
                wife = marriage.person2
            
            # Si les genres ne sont pas définis, assigner arbitrairement
            if not husband and not wife:
                husband = marriage.person1
                wife = marriage.person2
            elif not husband:
                husband = marriage.person2 if wife != marriage.person2 else marriage.person1
            elif not wife:
                wife = marriage.person2 if husband != marriage.person2 else marriage.person1
            
            # Trouver les enfants communs
            children = []
            if husband and wife:
                # Enfants du mari
                husband_children = set(rel.person2 for rel in Relationship.objects.filter(
                    tree=tree,
                    person1=husband,
                    relationship_type='parent'
                ))
                
                # Enfants de la femme
                wife_children = set(rel.person2 for rel in Relationship.objects.filter(
                    tree=tree,
                    person1=wife,
                    relationship_type='parent'
                ))
                
                # Enfants communs
                children = list(husband_children & wife_children)
            
            families.append({
                'id': f"F{self.family_counter}",
                'husband': husband,
                'wife': wife,
                'children': children,
                'marriage_date': marriage.start_date
            })
            
            self.family_counter += 1
        
        # Ajouter les familles avec un seul parent
        single_parents = set()
        
        parent_relationships = Relationship.objects.filter(
            tree=tree,
            relationship_type='parent'
        )
        
        for rel in parent_relationships:
            parent = rel.person1
            child = rel.person2
            
            # Vérifier si ce parent n'est pas déjà dans une famille avec ce enfant
            already_in_family = False
            for family in families:
                if child in family['children']:
                    if family['husband'] == parent or family['wife'] == parent:
                        already_in_family = True
                        break
            
            if not already_in_family:
                parent_key = (parent.id, child.id)
                if parent_key not in single_parents:
                    single_parents.add(parent_key)
                    
                    # Trouver tous les enfants de ce parent qui ne sont pas dans d'autres familles
                    parent_children = []
                    for child_rel in Relationship.objects.filter(
                        tree=tree,
                        person1=parent,
                        relationship_type='parent'
                    ):
                        child_candidate = child_rel.person2
                        in_other_family = any(
                            child_candidate in fam['children'] for fam in families
                        )
                        if not in_other_family:
                            parent_children.append(child_candidate)
                    
                    if parent_children:
                        family_data = {
                            'id': f"F{self.family_counter}",
                            'husband': parent if parent.gender == 'M' else None,
                            'wife': parent if parent.gender == 'F' else None,
                            'children': parent_children,
                            'marriage_date': None
                        }
                        
                        families.append(family_data)
                        self.family_counter += 1
        
        return families
    
    def _generate_family(self, family_data):
        """Génère les données GEDCOM pour une famille"""
        lines = [f"0 @{family_data['id']}@ FAM"]
        
        # Mari
        if family_data['husband']:
            husband_id = self.person_ids[family_data['husband']]
            lines.append(f"1 HUSB @{husband_id}@")
        
        # Femme
        if family_data['wife']:
            wife_id = self.person_ids[family_data['wife']]
            lines.append(f"1 WIFE @{wife_id}@")
        
        # Enfants
        for child in family_data['children']:
            child_id = self.person_ids[child]
            lines.append(f"1 CHIL @{child_id}@")
        
        # Date de mariage
        if family_data['marriage_date']:
            lines.append("1 MARR")
            gedcom_date = self._format_date(family_data['marriage_date'])
            lines.append(f"2 DATE {gedcom_date}")
        
        return lines
    
    def _format_date(self, date_obj):
        """Formate une date Python au format GEDCOM"""
        if not date_obj:
            return ""
        
        months = [
            'JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN',
            'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'
        ]
        
        day = date_obj.day
        month = months[date_obj.month - 1]
        year = date_obj.year
        
        return f"{day:02d} {month} {year}"
    
    def _split_text(self, text, max_length):
        """Divise un texte en lignes de longueur maximale"""
        if not text:
            return []
        
        lines = []
        remaining = text
        
        while remaining:
            if len(remaining) <= max_length:
                lines.append(remaining)
                break
            
            # Trouver le dernier espace avant la limite
            split_pos = remaining.rfind(' ', 0, max_length)
            if split_pos == -1:
                split_pos = max_length
            
            lines.append(remaining[:split_pos])
            remaining = remaining[split_pos:].lstrip()
        
        return lines