# Rapport quotidien — Observatoire du SI de la Librairie Wouri
**Date :** 2026-11-28 · **Matricule :** `933c0df6-be88-48de-9747-e20498247a5c` · **Collecte Wouri :** 434 requêtes (0 réponses 429)

## 1. État du catalogue — Catégorie suivie : *Cuisine*
- **Titres :** 50 · **Prix moyen :** 17 345 FCFA · **Ruptures de stock :** 13
- **Top 3 mieux notés** *(à note égale, le moins cher d'abord)* :
  1. **La Maison de Limbé** — 5/5 — 2 500 FCFA (`978-2-1742-8457-3`)
  2. **La Promesse du Nyong, tome 4** — 5/5 — 11 500 FCFA (`978-2-3138-7376-3`)
  3. **Le Marché d'Ebolowa** — 5/5 — 13 500 FCFA (`978-2-4279-5587-0`)

## 2. Écarts de facturation (rapprochement par ISBN)
- **Factures analysées :** 6 (19 lignes) · **Écarts de prix :** 3 · **Écarts de total :** 1
| Facture | ISBN | Prix facturé | Prix catalogue | Écart unitaire |
|---|---|---:|---:|---:|
| 2026-9655 | `978-2-2108-3950-3` | 28 750 FCFA | 28 000 FCFA | +750 FCFA |
| 2026-9013 | `978-2-6661-5317-5` | 22 250 FCFA | 23 750 FCFA | -1500 FCFA |
| 2026-6907 | `978-2-2977-9112-1` | 23 250 FCFA | 24 500 FCFA | -1250 FCFA |
- **Anomalie de total (2026-6931)** : affiché 102 750 FCFA vs somme 99 750 FCFA (écart : +3000 FCFA).

## 3. Composants en fin de vie (`endoflife.date`) et plan de mise à jour
- **Composants en fin de vie identifiés :** 5 / 6
| Priorité | Composant | Version | Serveur | Exposition | Fin de vie |
|---:|---|---|---|---|---|
| P1 | PHP (ancien site vitrine) | `7.4.33` | `srv-web-01` | Internet | OUI (2022-11-28) |
| P1 | Serveur Web nginx | `1.24.0` | `srv-web-01` | Internet | OUI (2024-04-23) |
| P1 | Système Ubuntu Server | `20.04` | `srv-web-01` | Internet | OUI (2025-05-31) |
| P1 | Bibliothèque OpenSSL | `3.0.17` | `srv-web-01` | Internet | OUI (2026-09-07) |
| P2 | Python (application de la boutique) | `3.9.21` | `srv-fichiers` | interne | OUI (2025-10-31) |
| P3 | Cache Redis | `7.2.10` | `srv-web-01` | Internet | ok |

## 4. Vulnérabilités critiques (NVD) et veille CERT-FR
- **CVE critiques NVD :** 30 · **Avis CERT-FR structurés (Volet IABD) :** 55
- **CVE-2002-1820** (CVSS `9.8` / CRITICAL) — PHP (ancien site vitrine) `7.4.33` (Internet)
- **CVE-2003-0545** (CVSS `9.8` / CRITICAL) — Bibliothèque OpenSSL `3.0.17` (Internet)
- **CVE-2004-0030** (CVSS `9.8` / CRITICAL) — PHP (ancien site vitrine) `7.4.33` (Internet)
- **CVE-2004-0285** (CVSS `9.8` / CRITICAL) — PHP (ancien site vitrine) `7.4.33` (Internet)
- **CVE-2007-1399** (CVSS `9.8` / CRITICAL) — PHP (ancien site vitrine) `7.4.33` (Internet)

## 5. Anomalies de trafic (incident du 3 novembre 2026)
- **Robot fautif :** IP `185.115.92.8` · User-Agent `Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)`
- **Activité :** 22629 requêtes (4083 réponses 429) de `2026-11-03T14:42:00+01:00` à `2026-11-03T15:51:59+01:00`, pic à **6 req/s** (342 req/min), pages visées : `[('/catalogue', 22629)]`.
