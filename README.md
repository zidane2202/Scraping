# Observatoire du SI — Librairie Wouri (TP Scraping M1 IABD)

Dépôt de travail pour le TP **« L'observatoire du SI de la Librairie Wouri »** (Master 1 IABD, KEYCE 2026-2027).

## Prérequis & installation

```powershell
# Activer l'environnement virtuel Python 3.13
.\.venv\Scripts\Activate.ps1

# Installer les dépendances
pip install -r requirements.txt
playwright install chromium
```

## Configuration

Copier `.env.example` vers `.env` et renseigner vos identifiants (le fichier `.env` est exclu de Git).

## Lancer le site d'entraînement local

```powershell
cd Librairie_Wouri
..\.venv\Scripts\python.exe serveur.py
```
