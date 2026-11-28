# Carnet de bord — Observatoire du SI de la Librairie Wouri

## 28/11/2026 — Installation, configuration et Mission 1 (cadrage)

### Travaux effectués
- Installation de Python 3.13.17, création de l'environnement virtuel `.venv` et installation de toutes les bibliothèques du syllabus (`requirements.txt`, `reportlab`, Chromium pour Playwright).
- Initialisation du dépôt Git à la racine (`main`) relié à GitHub, avec `.gitignore` excluant les secrets (`.env`, `fiche.env`, `.venv/`).
- Mise en place de la configuration centralisée dans `observatoire/config.py` (chargement du `.env`, `User-Agent` imposé, délais de politesse, routes et sélecteurs CSS).
- Vérification des `robots.txt` des 4 sources et rédaction du document de cadrage (`docs/cadrage.md`).

### Erreurs rencontrées et corrections
1. **Échec de la lecture des `robots.txt` sur `endoflife.date`** : `ConnectionResetError [WinError 10054]` lors du handshake TLS avec `requests`.
   - *Correction* : ajout d'un `try/except` par URL et tolérance aux pannes dans `externe_eol.py`. Lors du run final avec l'UUID personnel, `endoflife.date` a répondu normalement pour les 6 composants.
2. **Comportement des `robots.txt` sur NVD** : `services.nvd.nist.gov/robots.txt` renvoie `404` (absence de restriction selon RFC 9309) ; application stricte de la pause recommandée par le NIST (`6,2 s`).

---

## 28/11/2026 — Développement des collecteurs, passage sur UUID personnel et livrables

### Travaux effectués
- **Socle technique :** `observatoire/models.py` (Pydantic), `observatoire/http_client.py` (`robots.txt`, `Crawl-delay`, `429 Retry-After`, compteurs), `observatoire/storage.py` (SQLite avec `controles(chemin, jeton, jour)`, `reset()`, export JSONL).
- **Mission 2 & 3 :** `observatoire/catalogue.py` (400 livres, 0 rejet), `observatoire/client_dsi.py` (Playwright, 6 factures PDF, interception `/dsi/api/inventaire`, journaux DSI).
- **Volet IA (IABD approfondi) :** `observatoire/externe_certfr.py` — 55 avis CERT-FR valides, échantillon de 15 fiches vérifiées (`docs/fiche_jeu_donnees_certfr.md`).
- **Volet Cybersécurité & ASI (base) + NVD :** `observatoire/analyse_logs.py`, `observatoire/externe_eol.py`, `observatoire/externe_nvd.py`, `crontab.txt`.
- **Passage sur UUID personnel (`933c0df6-be88-48de-9747-e20498247a5c`) :** création de `Librairie_Wouri/fiche.env`, mise à jour de `.env`, redémarrage de `serveur.py` et collecte complète à froid (`python main.py --reset`).
  - Résultats : catégorie suivie **Cuisine** (50 titres, prix moyen 17 345 FCFA, 13 ruptures), **3 écarts de prix + 1 écart de total (`2026-6931`)**, **5/6 composants EOL** via `endoflife.date`, **30 CVE critiques NVD**, **55 avis CERT-FR**, robot fautif **`185.115.92.8` usurpant `Googlebot/2.1`** (22 629 requêtes), **434 requêtes Wouri / 0 réponse 429 / 430 jetons `controles`**.

### Erreurs rencontrées et corrections
1. **API NVD renvoyant 0 CVE sur `keywordSearch="nginx 1.24"` :** les descriptions CVE ne mentionnent pas toujours la branche mineure.
   - *Correction* : ciblage sur `keywordSearch=comp.produit` avec `cvssV3Severity="CRITICAL"` → 30 CVE critiques récupérées sur les 6 composants.
2. **`IndentationError` dans `observatoire/externe_nvd.py` (ligne 31) :** réalignement du bloc `params`.
3. **Regex `User-Agent` limitée à 20 caractères dans `serveur.py` face à un UUID de 36 caractères :** sans session partagée, les requêtes publiques sur le catalogue auraient été signées `anonyme`.
   - *Correction* : transmission du cookie `session_wouri` de Playwright au client `requests` (`client_dsi.py` + `main.py`), garantissant que tous les 430 jetons `controles` sont bien signés pour `933c0df6-be88-48de-9747-e20498247a5c`.
