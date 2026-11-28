# Rapport quotidien — Observatoire du SI de la Librairie Wouri
**Date :** 2026-11-28 · **Matricule :** `E0000` · **Collecte Wouri :** 434 requêtes (0 réponses 429)

## 1. État du catalogue — Catégorie suivie : *Jeunesse*
- **Titres :** 56 · **Prix moyen :** 16 853 FCFA · **Ruptures de stock :** 17
- **Top 3 mieux notés** *(à note égale, le moins cher d'abord)* :
  1. **Les Lumières de l'Adamaoua** — 5/5 — 4 250 FCFA (`978-2-4881-4553-9`)
  2. **La Saison de Bonanjo, tome 5** — 5/5 — 5 750 FCFA (`978-2-8138-5604-2`)
  3. **Le Silence de Mokolo** — 5/5 — 8 750 FCFA (`978-2-6687-6311-9`)

## 2. Écarts de facturation (rapprochement par ISBN)
- **Factures analysées :** 6 (18 lignes) · **Écarts de prix :** 3 · **Écarts de total :** 1
| Facture | ISBN | Prix facturé | Prix catalogue | Écart unitaire |
|---|---|---:|---:|---:|
| 2026-6012 | `978-2-1178-6401-2` | 13 000 FCFA | 12 000 FCFA | +1000 FCFA |
| 2026-7682 | `978-2-2319-1952-8` | 9 500 FCFA | 8 000 FCFA | +1500 FCFA |
| 2026-6432 | `978-2-9124-1046-2` | 26 500 FCFA | 24 500 FCFA | +2000 FCFA |
- **Anomalie de total (2026-6012)** : affiché 142 750 FCFA vs somme 138 750 FCFA (écart : +4000 FCFA).

## 3. Composants en fin de vie (`endoflife.date`) et plan de mise à jour
- **Composants en fin de vie identifiés :** 0 / 6
| Priorité | Composant | Version | Serveur | Exposition | Fin de vie |
|---:|---|---|---|---|---|
| P3 | Serveur Web nginx | `1.24.0` | `srv-web-01` | Internet | source_injoignable |
| P3 | Bibliothèque OpenSSL | `3.0.17` | `srv-web-01` | Internet | source_injoignable |
| P3 | PHP (ancien site vitrine) | `8.1.33` | `srv-web-01` | Internet | source_injoignable |
| P3 | Cache Redis | `8.2.1` | `srv-web-01` | Internet | source_injoignable |
| P3 | WordPress (blog) | `6.2.6` | `srv-blog` | Internet | source_injoignable |
| P4 | Python (application de la boutique) | `3.9.21` | `srv-fichiers` | interne | source_injoignable |

## 4. Vulnérabilités critiques (NVD) et veille CERT-FR
- **CVE critiques NVD :** 15 · **Avis CERT-FR structurés (Volet IABD) :** 55
- **CVE-2003-0545** (CVSS `9.8` / CRITICAL) — Bibliothèque OpenSSL `3.0.17` (Internet)
- **CVE-2007-6013** (CVSS `9.8` / CRITICAL) — WordPress (blog) `6.2.6` (Internet)
- **CVE-2010-1378** (CVSS `9.8` / CRITICAL) — Bibliothèque OpenSSL `3.0.17` (Internet)
- **CVE-2015-1000000** (CVSS `9.8` / CRITICAL) — WordPress (blog) `6.2.6` (Internet)
- **CVE-2015-1000001** (CVSS `9.8` / CRITICAL) — WordPress (blog) `6.2.6` (Internet)

## 5. Anomalies de trafic (incident du 3 novembre 2026)
- **Robot fautif :** IP `102.64.136.167` · User-Agent `Go-http-client/2.0`
- **Activité :** 22506 requêtes (4088 réponses 429) de `2026-11-03T12:23:00+01:00` à `2026-11-03T13:31:59+01:00`, pic à **6 req/s** (345 req/min), pages visées : `[('/catalogue', 22506)]`.
