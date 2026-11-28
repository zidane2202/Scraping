from datetime import date
from pathlib import Path


def _fcfa(val: float | int) -> str:
    return f"{int(round(val)):,}".replace(",", " ") + " FCFA"


def generer_rapport_quotidien(
    sortie: Path,
    *,
    matricule: str,
    stats_cat: dict,
    rapprochement: dict,
    eols: list[dict],
    vulns: list[dict],
    nb_avis_certfr: int,
    analyse_incident: dict,
    nb_req_wouri: int,
    nb_429_wouri: int,
) -> Path:
    """Produit le rapport quotidien d'une page en Markdown (Mission 4)."""
    jour = date.today().isoformat()
    rb = analyse_incident.get("robot_incident") or {}
    eols_crit = [e for e in eols if e["est_fin_de_vie"]]

    lignes = [
        "# Rapport quotidien — Observatoire du SI de la Librairie Wouri",
        f"**Date :** {jour} · **Matricule :** `{matricule}` · **Collecte Wouri :** {nb_req_wouri} requêtes ({nb_429_wouri} réponses 429)",
        "",
        f"## 1. État du catalogue — Catégorie suivie : *{stats_cat['categorie']}*",
        f"- **Titres :** {stats_cat['nb_titres']} · **Prix moyen :** {_fcfa(stats_cat['prix_moyen'])} · **Ruptures de stock :** {stats_cat['nb_ruptures']}",
        "- **Top 3 mieux notés** *(à note égale, le moins cher d'abord)* :",
    ]
    for i, b in enumerate(stats_cat["top3"], 1):
        lignes.append(f"  {i}. **{b['titre']}** — {b['note']}/5 — {_fcfa(b['prix'])} (`{b['isbn']}`)")

    lignes += [
        "",
        "## 2. Écarts de facturation (rapprochement par ISBN)",
        f"- **Factures analysées :** {rapprochement['nb_factures']} ({rapprochement['nb_lignes']} lignes) · "
        f"**Écarts de prix :** {len(rapprochement['ecarts_prix'])} · **Écarts de total :** {len(rapprochement['ecarts_totaux'])}",
    ]
    if rapprochement["ecarts_prix"]:
        lignes += ["| Facture | ISBN | Prix facturé | Prix catalogue | Écart unitaire |", "|---|---|---:|---:|---:|"]
        for e in rapprochement["ecarts_prix"]:
            lignes.append(
                f"| {e['facture']} | `{e['isbn']}` | {_fcfa(e['prix_facture'])} | {_fcfa(e['prix_catalogue'])} | {e['ecart_unitaire']:+d} FCFA |"
            )
    for et in rapprochement["ecarts_totaux"]:
        lignes.append(
            f"- **Anomalie de total ({et['facture']})** : affiché {_fcfa(et['total_affiche'])} vs somme {_fcfa(et['somme_lignes'])} (écart : {et['ecart']:+d} FCFA)."
        )

    lignes += [
        "",
        "## 3. Composants en fin de vie (`endoflife.date`) et plan de mise à jour",
        f"- **Composants en fin de vie identifiés :** {len(eols_crit)} / {len(eols)}",
        "| Priorité | Composant | Version | Serveur | Exposition | Fin de vie |",
        "|---:|---|---|---|---|---|",
    ]
    for e in eols:
        statut = f"OUI ({e['eol_date']})" if e["est_fin_de_vie"] else e["statut_api"]
        lignes.append(
            f"| P{e['priorite_maj']} | {e['libelle']} | `{e['version_installee']}` | `{e['serveur']}` | {e['exposition']} | {statut} |"
        )

    lignes += [
        "",
        "## 4. Vulnérabilités critiques (NVD) et veille CERT-FR",
        f"- **CVE critiques NVD :** {len(vulns)} · **Avis CERT-FR structurés (Volet IABD) :** {nb_avis_certfr}",
    ]
    for v in vulns[:5]:
        lignes.append(f"- **{v['cve_id']}** (CVSS `{v['cvss_score']}` / {v['severite']}) — {v['composant']} `{v['version']}` ({v['exposition']})")

    lignes += ["", "## 5. Anomalies de trafic (incident du 3 novembre 2026)"]
    if rb:
        lignes.append(f"- **Robot fautif :** IP `{rb['ip']}` · User-Agent `{rb['user_agent']}`")
        lignes.append(
            f"- **Activité :** {rb['nb_requetes']} requêtes ({rb['nb_429']} réponses 429) de `{rb['debut']}` à `{rb['fin']}`, "
            f"pic à **{rb['debit_max_req_s']} req/s** ({rb['debit_max_req_min']} req/min), pages visées : `{rb['prefixes_vises']}`."
        )

    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return sortie