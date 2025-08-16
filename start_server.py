#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script de démarrage du serveur Django avec configuration UTF-8 forcée
"""
import os
import sys
import locale

# Force UTF-8 encoding
os.environ['PYTHONIOENCODING'] = 'utf-8'
os.environ['PGCLIENTENCODING'] = 'UTF8'
os.environ['LC_ALL'] = 'C.UTF-8'
os.environ['LANG'] = 'C.UTF-8'

# Ensure proper encoding in Python
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ngrangue_backend.settings')

try:
    from django.core.management import execute_from_command_line
except ImportError as exc:
    raise ImportError(
        "Couldn't import Django. Are you sure it's installed and "
        "available on your PYTHONPATH environment variable? Did you "
        "forget to activate a virtual environment?"
    ) from exc

if __name__ == '__main__':
    # Run the server
    execute_from_command_line(['manage.py', 'runserver'])