# Rapport final — Observatoire du SI de la Librairie Wouri

**Étudiant :** Zidane Sontia (`KIA-23-2A-167`) · **Code unique (UUID) :** `933c0df6-be88-48de-9747-e20498247a5c` · **Spécialité :** M1 IABD · **Date :** 28 novembre 2026

---

## 1. Architecture et choix techniques

L'observatoire est structuré en package Python modulaire (`observatoire/`) piloté par un point d'entrée unique `main.py` :
- **Configuration centralisée (`observatoire/config.py`) :** lecture des secrets depuis `.env` (hors Git), `User-Agent` imposé (`ObservatoireWouri/1.0 (+933c0df6-be88-48de-9747-e20498247a5c; zsontia@gmail.com)`), délais de politesse, routes et sélecteurs CSS regroupés au même endroit afin de faciliter toute adaptation en cas d'évolution du site (v2).
- **Client HTTP poli (`observatoire/http_client.py`) :** session `requests` unique respectant `robots.txt` (`urllib.robotparser`), `Crawl-delay: 1`, gestion des HTTP `429` via `Retry-After` et comptage exact des requêtes et des `429`.
- **Collecte hybride adaptée à chaque source :**
  - *Espace client et DSI (Mission 3)* : **Playwright** (authentification CSRF + cookie `session_wouri`), `pdfplumber` pour l'extraction tabulaire des factures PDF, et **interception réseau** de l'API JSON interne `/dsi/api/inventaire` (plus fiable que le scraping du DOM rendu par JS). Le cookie de session `session_wouri` est transmis au client `requests` afin que tous les jetons `wouri-controle` soient signés pour l'UUID complet (36 caractères).
  - *Catalogue Wouri (Mission 2)* : `requests` + `BeautifulSoup` (`lxml`) combinant le bloc **JSON-LD** (données structurées stables) et le tableau HTML (stock exact, date de parution).
  - *Sources externes* : API officielle JSON pour **CERT-FR** (55 avis, volet IABD approfondi), **NVD v2.0** (30 CVE critiques, pause de 6,2 s sans clé API) et **endoflife.date** (volet ASI de base, 6/6 composants résolus).
- **Stockage et reproductibilité (`observatoire/storage.py`) :** base SQLite (`data/observatoire.db`) incluant la table obligatoire `controles(chemin, jeton, jour)` (430 jetons), export JSON Lines (`.jsonl`), et option `python main.py --reset` permettant de repartir d'une base vide sans intervention manuelle.

---

## 2. Difficultés rencontrées et limites

1. **Regex `User-Agent` du serveur avec un UUID de 36 caractères :** sur les pages publiques non connectées, le serveur identifie l'appelant via une regex limitée à 20 caractères (`{3,20}`). La transmission du cookie `session_wouri` de Playwright au client `requests` a permis de garantir l'identification exacte de l'UUID sur les 420 pages du catalogue sans modifier le serveur.
2. **Instabilité réseau ponctuelle sur `endoflife.date` :** lors des premiers tests en mode entraînement, le réseau réinitialisait la connexion TLS (`WinError 10054`). Le collecteur `externe_eol.py` a été rendu tolérant aux erreurs réseau, puis la collecte complète avec l'UUID personnel a récupéré 6/6 composants depuis l'API officielle `endoflife.date`.
3. **Recherche NVD par mot-clé (`keywordSearch`) :** inclure la version mineure dans `keywordSearch` renvoyait 0 résultat car les descriptions CVE ne mentionnent pas toujours la branche mineure en clair. La requête a été ajustée sur `keywordSearch=<produit>` + `cvssV3Severity=CRITICAL` (30 CVE critiques), avec pour limite que cela remonte aussi des CVE d'anciennes versions (un filtrage par CPE serait plus précis en production).

---

## 3. Réponses aux 6 questions du rapport (Section 8)

### Question 1 — Quelles factures présentent des anomalies ?

Sur les **6 factures** (19 lignes) de l'espace client (`933c0df6-be88-48de-9747-e20498247a5c`), **4 factures** présentent des anomalies (3 écarts de prix unitaire et 1 écart sur le total TTC) :

| Facture | Ligne (Titre / ISBN) | Qté | Prix facturé | Prix catalogue | Écart unitaire | Écart ligne |
|---|---|---:|---:|---:|---:|---:|
| **`2026-9655`** | *Le Marché du Mont Cameroun, tome 2* (`978-2-2108-3950-3`) | 3 | 28 750 FCFA | 28 000 FCFA | **+750 FCFA** | +2 250 FCFA |
| **`2026-9013`** | *Les Rives de Bafoussam* (`978-2-6661-5317-5`) | 2 | 22 250 FCFA | 23 750 FCFA | **-1 500 FCFA** | -3 000 FCFA |
| **`2026-6907`** | *Le Secret de Dschang* (`978-2-2977-9112-1`) | 3 | 23 250 FCFA | 24 500 FCFA | **-1 250 FCFA** | -3 750 FCFA |

- **Anomalie sur le total TTC :** la facture **`2026-6931`** affiche un total de **102 750 FCFA**, alors que la somme réelle de ses lignes est de **99 750 FCFA**, soit un écart de **+3 000 FCFA**.

### Question 2 — Quel robot est à l'origine de l'incident du 3 novembre ? Qu'est-ce qui le distingue du robot d'indexation et des visiteurs ?

- **Robot responsable :** IP **`185.115.92.8`**, User-Agent **`Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)`**.
- **Activité :** **22 629 requêtes** (sur 24 330 lignes au total, soit 93 % du trafic) concentrées entre **14h42 et 15h51** (~1h10), débit maximal de **6 req/s** (**342 req/min**), déclenchant **4 083 réponses `429`**, ciblant exclusivement `/catalogue` (`?tri=note`, `?tri=titre`, `?tri=prix`).
- **Usurpation d'identité :** ce robot se fait passer pour **Googlebot**, mais son IP (`185.115.92.8`) n'appartient pas aux plages officielles de Google (ex. `66.249.x.x`) et son comportement massif viole le `Crawl-delay: 1`.
- **Différences avec le robot d'indexation légitime (`bingbot/2.0`) :** `bingbot/2.0` opère depuis la plage officielle Microsoft (`40.77.167.x`), n'envoie que 2 à 3 requêtes espacées par IP et ne déclenche **aucune réponse `429`**.
- **Différences avec les visiteurs humains :** navigateurs Firefox/Chrome/Mobile (`Mozilla/5.0 ...`) depuis des IP camerounaises (`41.202.x.x`), 9 à 17 requêtes par session à ≤ 1 req/s, chargement de `/static/style.css`, navigation variée (`/`, `/recherche`, `/catalogue`, `/livre/...`), **0 réponse `429`**.
- **Trois mesures de protection proposées (Volet Cybersécurité — base) :**
  1. Limitation de débit par IP (`limit_req` Nginx / WAF) avec `429` + `Retry-After` et bannissement temporaire (`fail2ban`) en cas de récidive.
  2. Vérification reverse DNS (FCrDNS) des User-Agents revendiquant un robot connu (`Googlebot`, `Bingbot`) afin de bloquer les usurpations d'identité.
  3. Mise en cache HTTP des pages publiques du catalogue et alerting temps réel sur les pics de requêtes/seconde et de réponses `429`.

### Question 3 — Combien de requêtes votre collecte envoie-t-elle au site Wouri, et combien de réponses 429 recevez-vous ?

- **Total de requêtes envoyées au site Wouri :** **434 requêtes** (1 `/robots.txt` + 20 pages catalogue + 400 fiches livres + 13 requêtes authentifiées Playwright pour `/connexion`, `/compte`, 6 factures PDF, `/dsi/inventaire`, `/dsi/api/inventaire` et 2 journaux).
- **Nombre de réponses `429` reçues :** **0** (respect strict du `Crawl-delay: 1` de 1 seconde entre chaque requête).
- **Jetons de contrôle enregistrés dans `controles` :** **430**.

### Question 4 — Quels composants de votre inventaire sont en fin de vie, et dans quel ordre faut-il les mettre à jour ?

D'après l'API officielle `endoflife.date` interrogée pour les 6 composants de l'inventaire, **5 composants sur 6 sont en fin de vie**. L'ordre de mise à jour priorise d'abord les composants **en fin de vie exposés sur Internet (P1)** du plus ancien au plus récent, puis les composants **en fin de vie en réseau interne (P2)**, puis la maintenance courante (**P3**) :

| Ordre / Priorité | Composant | Version installée | Serveur | Exposition | Fin de vie (`endoflife.date`) | Dernière version cycle |
|---:|---|---|---|---|---|---|
| **1 (P1)** | **PHP** (ancien site vitrine) | `7.4.33` | `srv-web-01` | Internet | **OUI (`2022-11-28`)** | `7.4.33` (migrer vers 8.3/8.4) |
| **2 (P1)** | **Serveur Web nginx** | `1.24.0` | `srv-web-01` | Internet | **OUI (`2024-04-23`)** | `1.24.0` (migrer vers 1.26/1.28) |
| **3 (P1)** | **Système Ubuntu Server** | `20.04` | `srv-web-01` | Internet | **OUI (`2025-05-31`)** | `20.04.6` (migrer vers 24.04 LTS) |
| **4 (P1)** | **Bibliothèque OpenSSL** | `3.0.17` | `srv-web-01` | Internet | **OUI (`2026-09-07`)** | `3.0.22` (migrer vers 3.5 LTS) |
| **5 (P2)** | **Python** (application boutique) | `3.9.21` | `srv-fichiers` | Interne | **OUI (`2025-10-31`)** | `3.9.25` (migrer vers 3.12/3.13) |
| **6 (P3)** | **Cache Redis** | `7.2.10` | `srv-web-01` | Internet | Non (`2029-12-01`) | `7.2.17` (mise à jour mineure) |

### Question 5 — Comment la Librairie Wouri pourrait-elle détecter ou limiter votre propre collecte ?

- **User-Agent explicite** : `ObservatoireWouri/1.0 (+933c0df6-be88-48de-9747-e20498247a5c; zsontia@gmail.com)`.
- **Régularité mécanique** : parcours séquentiel exhaustif des 20 pages et des 400 fiches à intervalle constant de 1,0 s, sans chargement de `/static/style.css` pendant la phase `requests`.
- **Empreinte TLS / navigateur** : utilisation de `requests`/`urllib3` pour le catalogue, puis Chromium headless (Playwright) pour l'espace client.
- **Moyens de limitation :** réduire le quota par IP/session, exiger un jeton d'API dédié pour le catalogue, ou bloquer les clients présentant un rythme trop régulier sans chargement des ressources statiques.

### Question 6 — Quelles parties de votre code dépendent de la structure actuelle du site ?

Toutes les dépendances à la structure du site sont centralisées dans **`observatoire/config.py`** (`ROUTES` et `SELECTEURS`) :
- **Routes (`ROUTES`) :** `/catalogue/page-1.html`, `/connexion`, `/compte`, `/dsi/inventaire`, `/dsi/api/inventaire`, `/dsi/journaux/*.log`.
- **Sélecteurs HTML (`SELECTEURS`) :** `article.livre`, `h3 a`, `p.note`, `ul.pagination li.suivant a`, `table.infos tr`, `meta[name="wouri-controle"]`, `.categorie-suivie`, `table.factures a[href$='.pdf']`.
- **Structures non-DOM :** le format JSON de `/dsi/api/inventaire` (déjà préparé dans `client_dsi.py` pour accepter v1 et v2) et la mise en page des tableaux PDF dans `parser_facture_pdf()`.
- **Indépendants du HTML :** le bloc **JSON-LD** sur les fiches livres et la couche de stockage SQLite/JSONL.
