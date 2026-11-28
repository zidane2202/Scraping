# Carnet de bord — Observatoire du SI de la Librairie Wouri

## 28/11/2026 — Installation, configuration et Mission 1 (cadrage)

### Travaux effectués
- Installation de Python 3.13.17, création de l'environnement virtuel `.venv` et installation de toutes les bibliothèques du syllabus (`requirements.txt`, `reportlab`, Chromium pour Playwright).
- Initialisation du dépôt Git à la racine (`main`) relié à GitHub, avec `.gitignore` excluant les secrets (`.env`, `fiche.env`, `.venv/`).
- Mise en place de la configuration centralisée dans `observatoire/config.py` (chargement du `.env`, `User-Agent` imposé `ObservatoireWouri/1.0 (+E0000; zsontia@gmail.com)`, délais de politesse, routes et sélecteurs CSS).
- Vérification des `robots.txt` des 4 sources et rédaction du document de cadrage (`docs/cadrage.md`).

### Erreurs rencontrées et corrections
1. **Échec de la lecture des `robots.txt` sur `endoflife.date`** : `ConnectionResetError [WinError 10054]` lors du handshake TLS avec `requests`.
   - *Correction* : ajout d'un `try/except` par URL ; tests complémentaires avec `curl_cffi` et `curl.exe -4` confirmant un blocage/reset au niveau du réseau actuel. Le collecteur `externe_eol.py` a été rendu tolérant à cette panne (`source_injoignable`).
2. **Comportement des `robots.txt` sur NVD** : `services.nvd.nist.gov/robots.txt` renvoie `404` (absence de restriction selon RFC 9309) ; application stricte de la pause recommandée par le NIST (`6,2 s`).

---

## 28/11/2026 — Développement des collecteurs, analyses et collecte complète

### Travaux effectués
- **Socle technique :** `observatoire/models.py` (validation Pydantic), `observatoire/http_client.py` (respect `robots.txt`, `Crawl-delay`, gestion `429 Retry-After`, compteurs), `observatoire/storage.py` (SQLite avec table `controles(chemin, jeton, jour)`, méthode `reset()`, export JSON Lines).
- **Mission 2 :** `observatoire/catalogue.py` — collecte paginée des 20 pages et des 400 fiches livres (JSON-LD + HTML), calcul des statistiques sur la catégorie suivie (`Jeunesse` : 56 titres, prix moyen 16 853 FCFA, 17 ruptures).
- **Mission 3 :** `observatoire/client_dsi.py` — connexion Playwright, téléchargement et parsing `pdfplumber` des 6 factures PDF, interception réseau de `/dsi/api/inventaire` (6 composants), téléchargement des journaux DSI.
- **Volet IA (IABD approfondi) :** `observatoire/externe_certfr.py` — collecte de 55 avis CERT-FR valides (période `2026-11-20` → `2026-11-27`) et tirage d'un échantillon de 15 fiches pour vérification manuelle (`docs/fiche_jeu_donnees_certfr.md`).
- **Volet Cybersécurité & ASI (base) + NVD :** `observatoire/analyse_logs.py` (identification du robot `102.64.136.167` / `Go-http-client/2.0`, 22 506 requêtes), `observatoire/externe_eol.py`, `observatoire/externe_nvd.py`, `crontab.txt`.
- **Mission 4 & livrables :** `observatoire/rapprochement.py` (3 écarts de prix + 1 écart de total sur `2026-6012`), `observatoire/rapport.py`, `main.py` (avec `--reset`), puis rédaction de `docs/rapport_final.md` et `docs/declaration_ia.md`.

### Erreurs rencontrées et corrections
1. **API NVD renvoyant 0 CVE sur `keywordSearch="nginx 1.24"` :** les descriptions CVE ne mentionnent pas toujours la branche mineure en clair.
   - *Correction* : ciblage de la requête sur `keywordSearch=comp.produit` avec `cvssV3Severity="CRITICAL"` → 3 CVE critiques trouvées dès le test unitaire et 15 sur le run complet.
2. **`IndentationError` dans `observatoire/externe_nvd.py` (ligne 31) :** mauvaise indentation lors de la modification du dictionnaire `params`.
   - *Correction* : réalignement propre du bloc `params` dans la boucle `for comp in composants:`.
3. **Échappement des guillemets dans PowerShell** lors d'une commande `python -c` de test sur `externe_eol.py`.
   - *Correction* : simplification des guillemets dans la commande de test.
4. **Micro-coupure DNS pendant le run complet** (`NameResolutionError` sur `endoflife.date` et les 3 premiers composants NVD) : l'observatoire a continué proprement sans planter grâce aux `try/except`, permettant de collecter les 15 CVE NVD restantes et les 55 avis CERT-FR.
