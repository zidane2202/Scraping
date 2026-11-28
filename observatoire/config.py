import os
from pathlib import Path
from dotenv import load_dotenv

# 1. Chargement des variables du fichier .env à la racine du projet
RACINE = Path(__file__).resolve().parent.parent
load_dotenv(RACINE / ".env")

BASE_URL = os.getenv("WOURI_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
MATRICULE = os.getenv("WOURI_MATRICULE", "E0000")
MOT_DE_PASSE = os.getenv("WOURI_MOT_DE_PASSE", "entrainement")
COURRIEL = os.getenv("WOURI_COURRIEL", "zsontia@gmail.com")
NVD_API_KEY = os.getenv("NVD_API_KEY", "").strip()

# 2. User-Agent imposé par le sujet (Section 4)
USER_AGENT = f"ObservatoireWouri/1.0 (+{MATRICULE}; {COURRIEL})"

# 3. Dossiers et fichiers de sortie
DATA_DIR = RACINE / "data"
FACTURES_DIR = DATA_DIR / "factures"
LOGS_DIR = DATA_DIR / "logs"
DOCS_DIR = RACINE / "docs"
DB_PATH = DATA_DIR / "observatoire.db"

# 4. Délais de politesse (en secondes)
DELAI_WOURI = 1.0                          # Crawl-delay: 1 dans robots.txt
DELAI_NVD = 0.7 if NVD_API_KEY else 6.2   # NIST : 5 req / 30 s sans clé -> ~6 s
DELAI_CERTFR = 0.5
DELAI_EOL = 0.5

# 5. Routes et sélecteurs du site Wouri (centralisés pour faciliter le passage en v2)
ROUTES = {
    "robots": "/robots.txt",
    "catalogue_debut": "/catalogue/page-1.html",
    "connexion": "/connexion",
    "compte": "/compte",
    "inventaire_page": "/dsi/inventaire",
    "inventaire_api": "/dsi/api/inventaire",
    "log_incident": "/dsi/journaux/incident-2026-11-03.log",
    "log_mes_acces": "/dsi/journaux/mes-acces.log",
}

SELECTEURS = {
    # Jeton de contrôle sur chaque page HTML
    "meta_controle": 'meta[name="wouri-controle"]',

    # Catalogue (liste + pagination)
    "carte_livre": "article.livre",
    "lien_livre": "h3 a",
    "note_livre": "p.note",
    "page_suivante": "ul.pagination li.suivant a",

    # Fiche livre (JSON-LD + tableau HTML)
    "json_ld": 'script[type="application/ld+json"]',
    "infos_lignes": "table.infos tr",

    # Espace client
    "input_matricule": "#matricule",
    "input_mdp": "#mot_de_passe",
    "btn_connexion": 'button[type="submit"]',
    "categorie_suivie": ".categorie-suivie",
    "liens_factures": "table.factures a[href$='.pdf']",
}