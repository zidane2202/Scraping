# Mission 1 — Cadrage des sources et cartographie

## 1. Synthèse des 4 sources

| Source | Type | Limite de débit | Données perso (Loi 2024/017) | Rythme retenu |
|---|---|---|---|---|
| **Librairie Wouri** | HTML, JSON-LD, API, PDF, logs | `Crawl-delay: 1 s` (429 au-delà de 3 req/s) | **Oui** (client, IP, UA) | 1×/jour, pause `1,0 s` |
| **NVD (NIST)** | API JSON paginée (v2.0) | 5 req / 30 s sans clé (6 s conseillé) | **Non** | 1×/jour, pause `6,2 s` |
| **CERT-FR** | HTML + export JSON | Politesse recommandée (≤ 2 req/s) | **Non** | 1×/jour, pause `0,5 s` |
| **endoflife.date** | API JSON (bêta) | Politesse + cache par produit | **Non** | 1×/jour, pause `0,5 s` |

---

## 2. Fiche détaillée par source

### 2.1 Site Librairie Wouri (`http://127.0.0.1:8000`)
- **Type de collecte :** Pages Web statiques (HTML + JSON-LD), API JSON interne (`/dsi/api/inventaire`), documents PDF (factures), journaux texte (`.log`).
- **Contenu du `robots.txt` :**
  ```text
  User-agent: *
  Disallow: /recherche
  Disallow: /compte
  Disallow: /dsi/
  Crawl-delay: 1

  User-agent: GPTBot
  Disallow: /
  ```
- **Conditions d'utilisation :** Mission interne confiée par la DSI. `User-Agent` nominatif obligatoire (`ObservatoireWouri/1.0 (+MATRICULE; courriel)`), aucun contournement de protection, aucune lecture directe des fichiers du serveur.
- **Remarque sur `/compte` et `/dsi/` :** Ces routes sont en `Disallow` pour bloquer les robots anonymes externes ; l'observatoire y accède légitimement en tant qu'outil interne muni des identifiants fournis par la DSI. `/recherche` n'est jamais appelé.
- **Limite de débit :** `Crawl-delay: 1` et limiteur serveur (rafale de 6 requêtes puis 3 req/s → HTTP `429` avec `Retry-After: 2`).
- **Données personnelles (loi camerounaise n° 2024/017) :** **Oui** — nom et matricule du client (espace client et factures PDF), adresses IP et `User-Agent` (journaux d'accès). Finalité limitée à la supervision du SI ; secrets (`.env`, `fiche.env`) et logs exclus de Git.
- **Rythme retenu :** 1 exécution quotidienne le matin (07h00), avec **1,0 s** d'attente entre deux requêtes (~7 min pour tout le catalogue, 0 erreur `429`).

### 2.2 NVD — NIST (`https://services.nvd.nist.gov/rest/json/cves/2.0`)
- **Type de collecte :** API JSON paginée (REST v2.0).
- **Contenu du `robots.txt` :** `services.nvd.nist.gov/robots.txt` renvoie `404` (absence de restriction `robots.txt` selon la RFC 9309).
- **Conditions d'utilisation / Licence :** Données publiques du gouvernement américain (NIST Terms of Use), attribution recommandée.
- **Limite de débit :** Sans clé API : **5 requêtes par fenêtre de 30 s** (recommandation NIST : 6 s entre deux requêtes). Avec clé API : 50 requêtes / 30 s.
- **Données personnelles (loi n° 2024/017) :** **Aucune** (informations techniques publiques sur des CVE).
- **Rythme retenu :** 1 fois par jour, pause de **6,2 s** entre deux requêtes, uniquement pour les composants de l'inventaire.

### 2.3 CERT-FR (`https://www.cert.cyber.gouv.fr`)
- **Type de collecte :** Pages Web HTML (`/avis/`) et export JSON officiel (`/avis/<REF>/json/`).
- **Contenu du `robots.txt` :**
  ```text
  User-agent: *
  Disallow: /pdf
  Disallow: /tar
  Disallow: /js
  Disallow: /fonts
  Disallow: /fiche/
  ```
  Les chemins `/avis/` et `/avis/<REF>/json/` sont donc autorisés.
- **Conditions d'utilisation / Licence :** **Licence Ouverte / Etalab 2.0** (réutilisation libre avec mention de la source et de la date).
- **Limite de débit :** Aucune limite stricte publiée ; collecte polie à ≤ 2 req/s.
- **Données personnelles (loi n° 2024/017) :** **Aucune** (avis techniques de sécurité).
- **Rythme retenu :** 1 fois par jour, pause de **0,5 s** entre deux requêtes (au moins 50 avis pour le volet IABD).

### 2.4 `endoflife.date` (`https://endoflife.date/api/`)
- **Type de collecte :** API JSON (version bêta).
- **Contenu du `robots.txt` :** Inaccessible lors du test depuis le réseau actuel (réinitialisation TLS `WinError 10054`) ; l'API JSON est prévue pour un usage automatisé.
- **Conditions d'utilisation / Licence :** Données ouvertes communautaires (licence MIT sur le dépôt `endoflife-date`).
- **Limite de débit :** Aucune limite stricte publiée ; mise en cache locale par produit pour éviter les appels redondants.
- **Données personnelles (loi n° 2024/017) :** **Aucune** (dates de fin de support logiciel).
- **Rythme retenu :** 1 fois par jour, pause de **0,5 s** entre deux requêtes avec cache par produit.

---

## 3. Cartographie des pages du site Librairie Wouri

### Pages statiques (HTML + JSON-LD)
- `/` (accueil)
- `/robots.txt`
- `/catalogue/page-1.html` à `/catalogue/page-20.html` (pagination)
- `/livre/<slug>.html` (fiche détaillée avec bloc JSON-LD et tableau HTML)
- **Méthode :** `requests` + `BeautifulSoup` (`lxml`) + parsing JSON-LD.

### Page rendue en JavaScript
- `/dsi/inventaire` : la page HTML est vide au chargement et remplie dynamiquement par `/static/inventaire.js` via `fetch('/dsi/api/inventaire')`.
- **Méthode :** **Playwright** avec interception réseau de la réponse JSON `/dsi/api/inventaire`.

### Pages demandant une connexion (CSRF + cookie `session_wouri`)
- `/connexion` (formulaire POST protégé par jeton CSRF)
- `/compte` (catégorie suivie + liste des factures)
- `/compte/factures/<numero>.pdf` (factures PDF)
- `/dsi/`, `/dsi/inventaire`, `/dsi/api/inventaire`
- `/dsi/journaux/`, `/dsi/journaux/incident-2026-11-03.log`, `/dsi/journaux/mes-acces.log`
- **Méthode :** **Playwright** (connexion sur `/connexion`, puis réutilisation de la session pour télécharger les PDF et journaux).
