# Déclaration de l'usage d'outils d'IA

Conformément à la section 6 du sujet du TP *« L'observatoire du SI de la Librairie Wouri »*, voici le détail de mon utilisation d'un assistant IA (Antigravity / Gemini) durant la réalisation de ce travail.

## 1. Demandes faites à l'outil d'IA
- **Installation de l'environnement :** installation de Python 3.13.17, création du `.venv`, installation des bibliothèques du syllabus (`requirements.txt`, `reportlab`, Playwright + Chromium) et initialisation du dépôt Git.
- **Analyse du sujet et planification :** lecture du PDF du TP et découpage en étapes ordonnées adaptées à ma spécialité **IABD**.
- **Accompagnement pas à pas sur le code :** propositions de structure modulaire (`config.py`, `models.py`, `http_client.py`, `storage.py`, `catalogue.py`, `client_dsi.py`, `externe_certfr.py`, `externe_eol.py`, `externe_nvd.py`, `analyse_logs.py`, `rapprochement.py`, `rapport.py`, `main.py`) et aide au débogage (échappement PowerShell, indentation dans `externe_nvd.py`, diagnostic du reset TLS sur `endoflife.date`, ajustement du paramètre `keywordSearch` NVD, partage du cookie `session_wouri` pour supporter l'UUID de 36 caractères).
- **Mise en forme des documents Markdown :** restructuration de `docs/cadrage.md`, `docs/carnet_de_bord.md`, `docs/fiche_jeu_donnees_certfr.md` et `docs/rapport_final.md` à partir de mes propres données collectées.

## 2. Résultats conservés
- L'environnement Python 3.13 et le fichier `requirements.txt`.
- L'architecture modulaire du package `observatoire/` et du script `main.py` (avec `--reset` et configuration centralisée).
- Les documents Markdown rédigés à partir des résultats réels de ma collecte (`resume_run.json`, `observatoire.db`, `certfr_echantillon_15.json`).

## 3. Vérifications effectuées personnellement
- **Création et exécution pas à pas :** chaque module a été mis en place et testé individuellement dans mon terminal PowerShell (validation Pydantic, client HTTP poli sur `127.0.0.1:8000`, base SQLite + table `controles`, collecte partielle puis complète des 400 livres, Playwright + PDF + API inventaire, analyse du journal d'incident, 55 avis CERT-FR, NVD).
- **Vérification de la collecte complète à froid (`python main.py --reset`) avec mon UUID personnel (`933c0df6-be88-48de-9747-e20498247a5c`) :** contrôle du nombre de livres (400, 0 rejet), des 430 jetons dans `controles`, des 0 réponses `429`, des 3 écarts de prix + 1 écart de total (`2026-6931`), des 5/6 composants EOL via `endoflife.date`, des 30 CVE critiques NVD et de l'échantillon de 15 avis CERT-FR.
- **Contrôle des règles de sécurité et Git :** vérification que `.env`, `fiche.env` et `.venv/` sont bien exclus par `.gitignore` avant chaque `git push`.
