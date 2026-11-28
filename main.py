import argparse
import json
from datetime import datetime

from observatoire.analyse_logs import analyser_journal
from observatoire.catalogue import calculer_stats_categorie, collecter_catalogue
from observatoire.client_dsi import collecter_client_et_dsi
from observatoire.config import DATA_DIR, DOCS_DIR, MATRICULE
from observatoire.externe_certfr import collecter_certfr
from observatoire.externe_eol import collecter_eol
from observatoire.externe_nvd import collecter_nvd
from observatoire.http_client import ClientHTTPPoli
from observatoire.rapprochement import rapprocher_factures_catalogue
from observatoire.rapport import generer_rapport_quotidien
from observatoire.storage import BaseObservatoire


def parse_args():
    parser = argparse.ArgumentParser(description="Observatoire du SI — Librairie Wouri")
    parser.add_argument("--reset", action="store_true", help="Vide la base SQLite avant la collecte (soutenance)")
    parser.add_argument("--max-pages", type=int, default=None, help="Limite le nombre de pages catalogue (test rapide)")
    parser.add_argument("--max-livres", type=int, default=None, help="Limite le nombre de fiches livres (test rapide)")
    parser.add_argument("--certfr-limit", type=int, default=55, help="Nombre d'avis CERT-FR à collecter (défaut: 55)")
    parser.add_argument("--skip-external", action="store_true", help="Ignore endoflife.date, NVD et CERT-FR")
    return parser.parse_args()


def main():
    args = parse_args()
    db = BaseObservatoire()
    http = ClientHTTPPoli()

    try:
        if args.reset:
            print("[0/6] Réinitialisation de la base SQLite (--reset)...")
            db.reset()

        print(f"[1/6] Mission 3 — Playwright (connexion {MATRICULE}, factures PDF, inventaire JS, logs)...")
        dsi = collecter_client_et_dsi(db)
        if dsi.get("session_cookie"):
            http.session.cookies.set("session_wouri", dsi["session_cookie"])
        print(f"      Catégorie suivie : {dsi['categorie_suivie']} | Factures : {len(dsi['factures'])} | Composants : {len(dsi['inventaire'])}")

        print("[2/6] Mission 2 — Collecte paginée du catalogue et des fiches livres...")
        livres, nb_rejets = collecter_catalogue(http, db, max_pages=args.max_pages, max_livres=args.max_livres)
        stats_cat = calculer_stats_categorie(livres, dsi["categorie_suivie"])
        print(f"      Livres valides : {len(livres)} | Rejets : {nb_rejets} | Catégorie '{dsi['categorie_suivie']}' : {stats_cat['nb_titres']} titres")

        print("[3/6] Mission 4 — Rapprochement factures × catalogue par ISBN...")
        rapprochement = rapprocher_factures_catalogue(dsi["factures"], livres)
        print(f"      Écarts de prix : {len(rapprochement['ecarts_prix'])} | Écarts de total : {len(rapprochement['ecarts_totaux'])}")

        print("[4/6] Volet Cybersécurité — Analyse du journal du 3 novembre et de mes accès...")
        analyse_inc = analyser_journal(dsi["log_incident"])
        analyse_me = analyser_journal(dsi["log_mes_acces"])

        eols, vulns, avis_certfr = [], [], []
        if not args.skip_external:
            print("[5/6] Sources externes — endoflife.date (ASI), NVD (NIST) et CERT-FR (Volet IABD)...")
            eols = collecter_eol(dsi["inventaire"], http)
            vulns = collecter_nvd(dsi["inventaire"], http, par_composant=5)
            avis_certfr, ech_path = collecter_certfr(http, db, limite=args.certfr_limit)
            print(f"      NVD : {len(vulns)} CVE critiques | CERT-FR : {len(avis_certfr)} avis (échantillon 15 -> {ech_path})")
        else:
            print("[5/6] Sources externes ignorées (--skip-external).")

        total_req = http.nb_requetes + dsi["nb_requetes"]
        total_429 = http.nb_429 + dsi["nb_429"]

        print("[6/6] Génération du rapport quotidien et du résumé JSON...")
        rapport_path = generer_rapport_quotidien(
            DOCS_DIR / "rapport_quotidien.md",
            matricule=MATRICULE,
            stats_cat=stats_cat,
            rapprochement=rapprochement,
            eols=eols,
            vulns=vulns,
            nb_avis_certfr=len(avis_certfr),
            analyse_incident=analyse_inc,
            nb_req_wouri=total_req,
            nb_429_wouri=total_429,
        )

        resume = {
            "date": datetime.now().isoformat(timespec="seconds"),
            "matricule": MATRICULE,
            "stats_categorie": stats_cat,
            "nb_livres": len(livres),
            "nb_rejets": nb_rejets,
            "rapprochement": rapprochement,
            "eols": eols,
            "vulns_nvd": vulns,
            "nb_avis_certfr": len(avis_certfr),
            "analyse_incident": analyse_inc,
            "analyse_mes_acces": analyse_me,
            "metriques_wouri": {"total_requetes": total_req, "total_429": total_429},
        }
        (DATA_DIR / "resume_run.json").write_text(json.dumps(resume, ensure_ascii=False, indent=2), encoding="utf-8")

        print(f"Terminé ! Rapport généré : {rapport_path}")
        print(f"Total requêtes Wouri : {total_req} | Total réponses 429 : {total_429}")
    finally:
        db.close()


if __name__ == "__main__":
    main()