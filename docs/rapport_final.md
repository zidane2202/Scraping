# Rapport final — Observatoire du SI de la Librairie Wouri

**Étudiant :** Zidane Sontia (`KIA-23-2A-167`, exécuté en mode entraînement `E0000`) · **Spécialité :** M1 IABD · **Date :** 28 novembre 2026

---

## 1. Architecture et choix techniques

L'observatoire est structuré en package Python modulaire (`observatoire/`) piloté par un point d'entrée unique `main.py` :
- **Configuration centralisée (`observatoire/config.py`) :** lecture des secrets depuis `.env` (hors Git), `User-Agent` imposé (`ObservatoireWouri/1.0 (+MATRICULE; courriel)`), délais de politesse, routes et sélecteurs CSS regroupés au même endroit afin de faciliter toute adaptation en cas d'évolution du site (v2).
- **Client HTTP poli (`observatoire/http_client.py`) :** session `requests` unique respectant `robots.txt` (`urllib.robotparser`), `Crawl-delay: 1`, gestion des HTTP `429` via `Retry-After` et comptage exact des requêtes et des `429`.
- **Collecte hybride adaptée à chaque source :**
  - *Catalogue Wouri (Mission 2)* : `requests` + `BeautifulSoup` (`lxml`) en combinant le bloc **JSON-LD** (données structurées stables) et le tableau HTML (stock exact, date de parution).
  - *Espace client et DSI (Mission 3)* : **Playwright** (authentification CSRF + cookie `session_wouri`), `pdfplumber` pour l'extraction tabulaire des factures PDF, et **interception réseau** de l'API JSON interne `/dsi/api/inventaire` (plus fiable et moins fragile que le scraping du DOM rendu par JS).
  - *Sources externes* : API officielle JSON pour **CERT-FR** (55 avis, volet IABD approfondi), **NVD v2.0** (pause de 6,2 s sans clé API) et **endoflife.date** (volet ASI de base).
- **Stockage et reproductibilité (`observatoire/storage.py`) :** base SQLite (`data/observatoire.db`) incluant la table obligatoire `controles(chemin, jeton, jour)`, export JSON Lines (`.jsonl`), et option `python main.py --reset` permettant de repartir d'une base vide sans intervention manuelle.

---

## 2. Difficultés rencontrées et limites

1. **Indisponibilité réseau sur `endoflife.date` :** depuis le réseau utilisé lors des tests, les requêtes TLS vers `endoflife.date` ont systématiquement échoué (`ConnectionResetError [WinError 10054]` puis `NameResolutionError`), aussi bien avec `requests`, `curl_cffi` que `curl.exe -4`. Le module `externe_eol.py` a donc été rendu tolérant aux pannes (`statut_api: source_injoignable`) afin de ne jamais bloquer le reste de l'observatoire.
2. **Recherche NVD par mot-clé (`keywordSearch`) :** inclure la version mineure dans `keywordSearch` (ex. `nginx 1.24`) renvoyait 0 résultat car les descriptions CVE ne mentionnent pas toujours la branche mineure en clair. La requête a été ajustée sur le nom du produit filtré sur `cvssV3Severity=CRITICAL`, avec pour limite qu'elle remonte aussi des CVE historiques de versions plus anciennes (un filtrage précis par CPE serait plus exact en production).
3. **Micro-coupure DNS pendant la collecte complète :** lors du run complet, les 3 premiers composants NVD (`nginx`, `python`, `php`) ont échoué sur une coupure DNS temporaire, puis les 3 suivants (`openssl`, `redis`, `wordpress`) et les 55 avis CERT-FR ont tous réussi.

---

## 3. Réponses aux 6 questions du rapport (Section 8)

### Question 1 — Quelles factures présentent des anomalies ?

Sur les **6 factures** (18 lignes) de l'espace client (`E0000`), **3 factures** présentent des anomalies (3 écarts de prix unitaire et 1 écart sur le total TTC) :

| Facture | Ligne (Titre / ISBN) | Qté | Prix facturé | Prix catalogue | Écart unitaire | Écart ligne |
|---|---|---:|---:|---:|---:|---:|
| **`2026-6012`** | *La Promesse d'Ebolowa* (`978-2-1178-6401-2`) | 3 | 13 000 FCFA | 12 000 FCFA | **+1 000 FCFA** | +3 000 FCFA |
| **`2026-7682`** | *Les Lumières du Littoral* (`978-2-2319-1952-8`) | 2 | 9 500 FCFA | 8 000 FCFA | **+1 500 FCFA** | +3 000 FCFA |
| **`2026-6432`** | *La Route de Bonabéri, tome 3* (`978-2-9124-1046-2`) | 3 | 26 500 FCFA | 24 500 FCFA | **+2 000 FCFA** | +6 000 FCFA |

- **Anomalie supplémentaire sur le total :** la facture **`2026-6012`** affiche un total TTC de **142 750 FCFA**, alors que la somme réelle de ses lignes est de **138 750 FCFA**, soit un écart de **+4 000 FCFA**.

### Question 2 — Quel robot est à l'origine de l'incident du 3 novembre ? Qu'est-ce qui le distingue du robot d'indexation et des visiteurs ?

- **Robot responsable :** IP **`102.64.136.167`**, User-Agent **`Go-http-client/2.0`**.
- **Activité :** **22 506 requêtes** (sur 24 152 lignes au total, soit 93 % du trafic) concentrées entre **12h23 et 13h31** (~1h09), avec un débit maximal de **6 req/s** (**345 req/min**), déclenchant **4 088 réponses `429`** et **721 erreurs `503`**, ciblant exclusivement `/catalogue` (avec combinaisons `?tri=note`, `?tri=titre`, `?tri=prix`).
- **Différences avec le robot d'indexation (`bingbot/2.0`) :** `bingbot/2.0` opère depuis la plage officielle Microsoft (`40.77.167.x`), envoie seulement quelques requêtes espacées par IP (3–4 requêtes), ne déclenche **aucune `429` ni `503`**, et s'identifie avec une URL de documentation.
- **Différences avec les visiteurs humains :** les visiteurs utilisent des navigateurs Chrome/Mobile (`Mozilla/5.0 ...`) depuis des IP camerounaises (`41.202.x.x`, `154.72.x.x`), envoient ~9 requêtes par session à ≤ 1 req/s, chargent les ressources statiques (`/static/style.css`) et naviguent entre `/`, `/recherche`, `/catalogue` et `/livre/...`, avec **0 réponse `429`**.
- **Trois mesures de protection proposées (Volet Cybersécurité — base) :**
  1. Limitation de débit par IP (`limit_req` Nginx / WAF) avec `429` + `Retry-After` et bannissement temporaire (`fail2ban`) en cas de dépassement prolongé.
  2. Filtrage des agents génériques agressifs (`Go-http-client`, etc.) et vérification reverse DNS (FCrDNS) des robots revendiquant un moteur d'indexation connu.
  3. Mise en cache HTTP des pages publiques du catalogue et alerting temps réel sur les pics de requêtes/seconde et de codes `429`/`503`.

### Question 3 — Combien de requêtes votre collecte envoie-t-elle au site Wouri, et combien de réponses 429 recevez-vous ?

- **Total de requêtes envoyées au site Wouri :** **434 requêtes** (1 `/robots.txt` + 20 pages catalogue + 400 fiches livres + 13 requêtes authentifiées Playwright pour `/connexion`, `/compte`, 6 factures PDF, `/dsi/inventaire`, `/dsi/api/inventaire` et 2 journaux).
- **Nombre de réponses `429` reçues :** **0** (grâce au respect strict du `Crawl-delay: 1` de 1 seconde entre chaque requête).
- **Jetons de contrôle enregistrés dans `controles` :** **430**.

### Question 4 — Quels composants de votre inventaire sont en fin de vie, et dans quel ordre faut-il les mettre à jour ?

Lors de l'exécution, l'API `endoflife.date` était injoignable depuis ce réseau (`source_injoignable`). D'après l'inventaire collecté (6 composants) et les cycles de support éditeurs connus en novembre 2026, le plan de mise à jour ordonné (priorité aux composants **en fin de vie + exposés sur Internet**) est :

| Priorité | Composant | Version installée | Serveur | Exposition | Statut fin de vie (nov. 2026) |
|---:|---|---|---|---|---|
| **P1** | **PHP** (ancien site vitrine) | `8.1.33` | `srv-web-01` | Internet | **Fin de vie** (fin support sécurité 31/12/2025) |
| **P1** | **Serveur Web nginx** | `1.24.0` | `srv-web-01` | Internet | **Fin de vie** (branche 1.24 remplacée par 1.26/1.28) |
| **P1** | **WordPress** (blog) | `6.2.6` | `srv-blog` | Internet | **Fin de vie** (ancienne branche 6.2) |
| **P2** | **Python** (application boutique) | `3.9.21` | `srv-fichiers` | Interne | **Fin de vie** (fin de support octobre 2025) |
| **P3** | **Bibliothèque OpenSSL** | `3.0.17` | `srv-web-01` | Internet | Supporté (3.0 LTS jusqu'en sept. 2026 → à vérifier/migrer vers 3.5 LTS) |
| **P3** | **Cache Redis** | `8.2.1` | `srv-web-01` | Internet | Supporté (branche récente 8.x, veille active) |

### Question 5 — Comment la Librairie Wouri pourrait-elle détecter ou limiter votre propre collecte ?

Dans le journal `mes-acces.log`, notre collecte laisse plusieurs traces facilement identifiables :
- **User-Agent explicite** : `ObservatoireWouri/1.0 (+E0000; zsontia@gmail.com)` (identifie volontairement le robot).
- **Régularité mécanique** : parcours séquentiel exhaustif des 20 pages et des 400 fiches à intervalle constant de 1,0 s, sans chargement de `/static/style.css` pendant la phase `requests`.
- **Empreinte TLS / navigateur** : utilisation de `requests`/`urllib3` (empreinte JA3/TLS différente d'un navigateur) pour le catalogue, puis Chromium headless (Playwright) pour l'espace client.
- **Moyens de limitation :** réduire le quota par IP/session, imposer une authentification ou des jetons/clés API pour l'accès catalogue, bloquer les requêtes ne chargeant pas les ressources statiques ou présentant un rythme trop régulier.

### Question 6 — Quelles parties de votre code dépendent de la structure actuelle du site ?

Toutes les dépendances à la structure du site ont été volontairement centralisées dans **`observatoire/config.py`** (`ROUTES` et `SELECTEURS`) :
- **Routes (`ROUTES`) :** `/catalogue/page-1.html`, `/connexion`, `/compte`, `/dsi/inventaire`, `/dsi/api/inventaire`, `/dsi/journaux/*.log`.
- **Sélecteurs HTML (`SELECTEURS`) :** `article.livre`, `h3 a`, `p.note`, `ul.pagination li.suivant a`, `table.infos tr`, `meta[name="wouri-controle"]`, `.categorie-suivie`, `table.factures a[href$='.pdf']`.
- **Structure des données externes au DOM :** le format des clés JSON renvoyées par `/dsi/api/inventaire` (déjà conçu dans `client_dsi.py` pour supporter les deux formats v1 et v2) et la mise en page des tableaux PDF dans `parser_facture_pdf()`.
- **En revanche**, le bloc **JSON-LD** (`script[type="application/ld+json"]`) sur les fiches livres et le stockage SQLite/JSONL restent indépendants des changements de classes CSS.
