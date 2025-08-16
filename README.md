# Ngrangue Backend - Application de Généalogie

Backend Django pour l'application de généalogie Ngrangue, permettant de créer, gérer et partager des arbres généalogiques.

## Fonctionnalités

- **Gestion des utilisateurs** : Authentification JWT, profils utilisateurs
- **Arbres généalogiques** : Création et gestion d'arbres familiaux
- **Personnes** : Profils détaillés avec informations biographiques
- **Relations** : Gestion des liens familiaux (parents, enfants, conjoints)
- **Médias** : Upload et gestion de photos et documents
- **Permissions** : Partage sécurisé des arbres avec d'autres utilisateurs
- **Recherche** : Recherche full-text avancée dans PostgreSQL
- **Rapports** : Génération de rapports PDF (ascendance, descendance, statistiques)
- **Import/Export GEDCOM** : Compatibilité avec le format standard de généalogie
- **WebSocket** : Collaboration en temps réel
- **API REST** : Interface complète pour le frontend

## Installation

### Prérequis

- Python 3.9+
- PostgreSQL 12+
- Redis (pour Celery et WebSocket)

### Configuration

1. **Cloner le projet**
```bash
git clone <repository-url>
cd ngrangue-backend
```

2. **Créer un environnement virtuel**
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate  # Windows
```

3. **Installer les dépendances**
```bash
pip install -r requirements.txt
```

4. **Configuration de la base de données**
```bash
# Créer la base de données PostgreSQL
createdb ngrangue_db

# Copier le fichier d'environnement
cp .env.example .env

# Éditer .env avec vos paramètres
```

5. **Migrations**
```bash
python manage.py makemigrations
python manage.py migrate
```

6. **Créer un superutilisateur**
```bash
python manage.py createsuperuser
```

7. **Lancer le serveur de développement**
```bash
python manage.py runserver
```

### Services additionnels

**Redis** (pour WebSocket et Celery)
```bash
# Ubuntu/Debian
sudo apt install redis-server

# macOS
brew install redis

# Démarrer Redis
redis-server
```

**Celery** (tâches asynchrones)
```bash
# Dans un terminal séparé
celery -A ngrangue_backend worker -l info
```

**WebSocket** (collaboration temps réel)
```bash
# Le serveur ASGI est déjà configuré avec runserver
# Pour la production, utiliser daphne ou uvicorn
```

## Structure du projet

```
ngrangue-backend/
├── ngrangue_backend/          # Configuration Django
├── users/                     # Gestion des utilisateurs
├── genealogy/                 # Modèles principaux (arbres, personnes, relations)
├── permissions/               # Système de permissions et partage
├── media_files/              # Gestion des fichiers médias
├── search/                   # Recherche avancée
├── reports/                  # Génération de rapports PDF
├── gedcom_handler/           # Import/Export GEDCOM
├── requirements.txt          # Dépendances Python
└── README.md
```

## API Endpoints

### Authentification
- `POST /api/auth/users/` - Inscription
- `POST /api/auth/jwt/create/` - Connexion (JWT)
- `POST /api/auth/jwt/refresh/` - Rafraîchir le token

### Arbres généalogiques
- `GET /api/genealogy/trees/` - Liste des arbres
- `POST /api/genealogy/trees/` - Créer un arbre
- `GET /api/genealogy/trees/{id}/` - Détails d'un arbre
- `GET /api/genealogy/trees/{id}/statistics/` - Statistiques

### Personnes
- `GET /api/genealogy/persons/` - Liste des personnes
- `POST /api/genealogy/persons/` - Créer une personne
- `GET /api/genealogy/persons/{id}/` - Détails d'une personne

### Relations
- `GET /api/genealogy/relationships/` - Liste des relations
- `POST /api/genealogy/relationships/` - Créer une relation

### Médias
- `GET /api/media/` - Liste des médias
- `POST /api/media/` - Upload d'un fichier
- `GET /api/media/person/{id}/` - Médias d'une personne

### Recherche
- `GET /api/search/?q=terme` - Recherche globale
- `GET /api/search/persons/` - Recherche avancée de personnes
- `GET /api/search/suggestions/?q=terme` - Suggestions

### Rapports
- `GET /api/reports/trees/{id}/statistics/` - Statistiques détaillées
- `GET /api/reports/persons/{id}/ancestry/` - Rapport d'ascendance
- `POST /api/reports/generate-pdf/` - Génération PDF

### GEDCOM
- `POST /api/gedcom/import/` - Import GEDCOM
- `GET /api/gedcom/export/{tree_id}/` - Export GEDCOM
- `POST /api/gedcom/validate/` - Validation GEDCOM

### Permissions
- `GET /api/permissions/trees/{id}/permissions/` - Permissions d'un arbre
- `POST /api/permissions/trees/{id}/permissions/` - Accorder une permission
- `POST /api/permissions/use-share-link/` - Utiliser un lien de partage

## Configuration de production

### Variables d'environnement

```env
DEBUG=False
SECRET_KEY=your-production-secret-key
DATABASE_URL=postgresql://user:password@localhost:5432/ngrangue_db
REDIS_URL=redis://localhost:6379/0
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
CORS_ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
```

### Déploiement

1. **Collecte des fichiers statiques**
```bash
python manage.py collectstatic
```

2. **Serveur WSGI** (Gunicorn)
```bash
pip install gunicorn
gunicorn ngrangue_backend.wsgi:application
```

3. **Serveur ASGI** (pour WebSocket)
```bash
pip install daphne
daphne ngrangue_backend.asgi:application
```

4. **Proxy inverse** (Nginx)
```nginx
server {
    listen 80;
    server_name yourdomain.com;
    
    location /static/ {
        alias /path/to/staticfiles/;
    }
    
    location /media/ {
        alias /path/to/media/;
    }
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    
    location /ws/ {
        proxy_pass http://127.0.0.1:8001;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

## Tests

```bash
# Lancer tous les tests
python manage.py test

# Tests d'une app spécifique
python manage.py test genealogy

# Avec couverture
pip install coverage
coverage run --source='.' manage.py test
coverage report
```

## Contribution

1. Fork le projet
2. Créer une branche feature (`git checkout -b feature/nouvelle-fonctionnalite`)
3. Commit les changements (`git commit -am 'Ajouter nouvelle fonctionnalité'`)
4. Push vers la branche (`git push origin feature/nouvelle-fonctionnalite`)
5. Créer une Pull Request

## Licence

Ce projet est sous licence MIT. Voir le fichier `LICENSE` pour plus de détails.

## Support

Pour toute question ou problème :
- Créer une issue sur GitHub
- Consulter la documentation API
- Vérifier les logs d'erreur dans `logs/`

## Roadmap

- [ ] Intégration avec des services de recherche généalogique
- [ ] Support multi-langues
- [ ] Application mobile
- [ ] Intelligence artificielle pour suggestions
- [ ] Intégration avec des archives numériques