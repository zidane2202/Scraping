# Fiche de jeu de données — Avis de sécurité CERT-FR (Volet IA — IABD)

## 1. Métadonnées générales

| Champ | Valeur |
|---|---|
| **Nom du jeu de données** | `avis_certfr.jsonl` (et table SQLite `avis_certfr` dans `data/observatoire.db`) |
| **Provenance** | CERT-FR — ANSSI (`https://www.cert.cyber.gouv.fr/avis/` et export JSON officiel `/avis/<REF>/json/`) |
| **Licence** | **Licence Ouverte / Etalab 2.0** (réutilisation libre avec mention de la source et de la date) |
| **Date de collecte** | `2026-11-28` |
| **Volume collecté** | **55 avis** validés par Pydantic (`AvisCertFR`), **0 rejet** |
| **Période couverte** | Du **`2026-11-20`** au **`2026-11-27`** (`CERTFR-2026-AVI-1598` à `CERTFR-2026-AVI-1640`) |
| **Méthode d'extraction** | Règles déterministes sur l'export JSON officiel CERT-FR + expression régulière de secours sur les CVE (`CVE-\d{4}-\d{4,7}`) |

---

## 2. Schéma des champs (`AvisCertFR` — Pydantic)

| Champ | Type | Description |
|---|---|---|
| `reference` | `str` | Identifiant unique CERT-FR validé par regex (`^CERTFR-\d{4}-AVI-\d+$`) |
| `titre` | `str` | Intitulé officiel de l'avis |
| `date_publication` | `str` | Date de publication initiale au format ISO (`YYYY-MM-DD`) |
| `produits` | `list[str]` | Liste des systèmes et versions affectés (`affected_systems`) |
| `risques` | `list[str]` | Catégories de risques normalisées par le CERT-FR (`risks`) |
| `cve` | `list[str]` | Liste triée et dédupliquée des identifiants CVE associés |
| `correctif` | `str` | Recommandation / section *Solution* extraite de l'avis |
| `url` | `str` | Lien canonique vers l'avis sur `cert.cyber.gouv.fr` |
| `collecte_le` | `str` | Date de collecte ISO (`YYYY-MM-DD`) |

---

## 3. Vérification manuelle sur échantillon de 15 fiches (`data/certfr_echantillon_15.json`)

Un échantillon stratifié de **15 avis** répartis uniformément sur l'ensemble des 55 avis a été vérifié champ par champ par rapport aux avis sources du CERT-FR :

| # | Référence | Date | Produits | Risques | CVE | Correctif | Conforme à la source |
|---:|---|---|---:|---:|---:|---|---|
| 1 | `CERTFR-2026-AVI-1640` | 2026-11-27 | 7 | 6 | 116 | Générique (bulletin éditeur) | Oui (correctif générique) |
| 2 | `CERTFR-2026-AVI-1637` | 2026-11-27 | 7 | 8 | 100 | Générique (bulletin éditeur) | Oui (correctif générique) |
| 3 | `CERTFR-2026-AVI-1634` | 2026-11-27 | 1 | 5 | 19 | Générique (bulletin éditeur) | Oui (correctif générique) |
| 4 | `CERTFR-2026-AVI-1631` | 2026-11-27 | 4 | 3 | 3 | Générique (bulletin éditeur) | Oui (correctif générique) |
| 5 | `CERTFR-2026-AVI-1628` | 2026-11-26 | 1 | 8 | 23 | Générique (bulletin éditeur) | Oui (correctif générique) |
| 6 | `CERTFR-2026-AVI-1625` | 2026-11-26 | 1 | 8 | 199 | Générique (bulletin éditeur) | Oui (correctif générique) |
| 7 | `CERTFR-2026-AVI-1622` | 2026-11-25 | 8 | 7 | 23 | Générique (bulletin éditeur) | Oui (correctif générique) |
| 8 | `CERTFR-2026-AVI-1619` | 2026-11-25 | 4 | 3 | 10 | Générique (bulletin éditeur) | Oui (correctif générique) |
| 9 | `CERTFR-2026-AVI-1616` | 2026-11-25 | 5 | 5 | 124 | Générique (bulletin éditeur) | Oui (correctif générique) |
| 10 | `CERTFR-2026-AVI-1613` | 2026-11-24 | 5 | 1 | 4 | Générique (bulletin éditeur) | Oui (correctif générique) |
| 11 | `CERTFR-2026-AVI-1610` | 2026-11-24 | 7 | 2 | **0** | Générique (bulletin éditeur) | Oui (aucune CVE publiée) |
| 12 | `CERTFR-2026-AVI-1607` | 2026-11-23 | 2 | 5 | 2 | Générique (bulletin éditeur) | Oui (correctif générique) |
| 13 | `CERTFR-2026-AVI-1604` | 2026-11-23 | 6 | 1 | 1 | Générique (bulletin éditeur) | Oui (correctif générique) |
| 14 | `CERTFR-2026-AVI-1601` | 2026-11-23 | 2 | 1 | **0** | Générique (bulletin éditeur) | Oui (aucune CVE publiée) |
| 15 | `CERTFR-2026-AVI-1598` | 2026-11-20 | 9 | 4 | 6 | Générique (bulletin éditeur) | Oui (correctif générique) |

### Mesure de justesse par champ (sur 15 fiches)

| Champ | Fidélité à la source | Utilité métier directe | Commentaire |
|---|---:|---:|---|
| `reference` | **15 / 15 (100 %)** | **100 %** | Identifiant strictement validé par regex |
| `produits` | **15 / 15 (100 %)** | **100 %** | Systèmes et plages de versions fidèlement extraits |
| `risques` | **15 / 15 (100 %)** | **100 %** | Catégories normalisées CERT-FR sans perte |
| `cve` | **15 / 15 (100 %)** | **13 / 15 (86,7 %)** | 2 avis (`1610` et `1601`) n'ont pas de CVE publiée par l'éditeur au moment de l'avis |
| `correctif` | **15 / 15 (100 %)** | **0 / 15 (0 % actionnable seul)** | Le CERT-FR renvoie systématiquement vers le bulletin éditeur sans isoler la version cible dans le champ `solution` |

### Analyse des cas d'échec et limites d'extraction
1. **Correctifs non actionnables dans le champ `solution`** : sur les 15 fiches vérifiées, le texte de la section *Solution* est une formule générique (*« Se référer au bulletin de sécurité de l'éditeur pour l'obtention des correctifs »*). La version corrective réelle se trouve en fait formulée en langage naturel dans le champ `produits` (ex. *« versions antérieures à 8.3.0.8 »* ou *« sans le correctif APAR PH74000 »*). Une règle complémentaire (ou un LLM) permettrait d'extraire la version cible depuis `produits`.
2. **Avis sans CVE attribuée (`1610`, `1601`)** : lorsque l'éditeur ne publie pas de numéro CVE dans son bulletin initial, le champ `cve` reste légitimement vide (`[]`). Ce n'est pas une erreur d'extraction mais une limite intrinsèque de la source au moment de la publication.
3. **Fenêtre temporelle courte** : 55 avis récents ne couvrent qu'environ une semaine (20 au 27 novembre 2026) ; une collecte incrémentale quotidienne est nécessaire pour constituer un historique représentatif.

---

## 4. Limites et usages permis

- **Usages permis :** veille cybersécurité, enrichissement d'un tableau de bord DSI, constitution d'un corpus RAG ou d'un jeu d'évaluation NLP/extraction structurée (sous réserve de citer la source « CERT-FR / ANSSI » et la date de collecte conformément à la licence Etalab 2.0).
- **Usages déconseillés / limites :** ne pas se fier au seul champ `correctif` pour automatiser une mise à jour ; ne pas conclure à l'absence de vulnérabilité d'un produit uniquement parce qu'il n'apparaît pas sur la fenêtre de 8 jours collectée.
