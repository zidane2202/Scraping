from datetime import date

from observatoire.config import DATA_DIR, DELAI_EOL
from observatoire.http_client import ClientHTTPPoli
from observatoire.models import ComposantSI
from observatoire.storage import exporter_jsonl

ENDOFLIFE_URL = "https://endoflife.date/api/{produit}.json"

ALIASES = {
    "postgres": "postgresql",
    "httpd": "apache",
    "apache2": "apache",
    "node": "nodejs",
    "python3": "python",
}


def _trouver_cycle(cycles: list[dict], version: str) -> dict | None:
    parties = version.strip().split(".")
    candidats = []
    if len(parties) >= 2:
        candidats.append(f"{parties[0]}.{parties[1]}")
    if parties:
        candidats.append(parties[0])
    candidats.append(version.strip())

    for cand in candidats:
        for c in cycles:
            if str(c.get("cycle", "")).lower() == cand.lower():
                return c
    return None


def _est_fin_de_vie(eol_val) -> tuple[bool, str | None]:
    if isinstance(eol_val, bool):
        return eol_val, ("EOL" if eol_val else None)
    if isinstance(eol_val, str) and eol_val:
        try:
            return date.fromisoformat(eol_val[:10]) <= date.today(), eol_val[:10]
        except ValueError:
            return False, eol_val
    return False, None


def _priorite(est_eol: bool, exposition: str) -> tuple[int, str]:
    expose = any(k in exposition.lower() for k in ("internet", "public", "externe", "dmz"))
    if est_eol and expose:
        return 1, "Fin de vie + exposé sur Internet (mise à jour urgente)"
    if est_eol:
        return 2, "Fin de vie en réseau interne (mise à jour prioritaire)"
    if expose:
        return 3, "Supporté mais exposé sur Internet (veille active)"
    return 4, "Supporté en réseau interne (maintenance normale)"


def collecter_eol(composants: list[ComposantSI], http: ClientHTTPPoli) -> list[dict]:
    """Interroge endoflife.date pour chaque composant et retourne le plan de mise à jour ordonné."""
    cache: dict[str, list[dict] | None] = {}
    resultats: list[dict] = []

    for comp in composants:
        slug = ALIASES.get(comp.produit.lower(), comp.produit.lower())
        if slug not in cache:
            try:
                resp = http.get(
                    ENDOFLIFE_URL.format(produit=slug),
                    respecter_robots=False,
                    delai_min=DELAI_EOL,
                    compter_wouri=False,
                )
                cache[slug] = resp.json() if resp.status_code == 200 else []
            except Exception as exc:
                print(f"  [endoflife.date] Impossible de joindre {slug} : {exc}")
                cache[slug] = None

        cycles = cache[slug]
        if cycles is None:
            statut = "source_injoignable"
            est_eol, eol_date, derniere, cycle = False, None, None, comp.version
        else:
            match = _trouver_cycle(cycles, comp.version)
            if match:
                est_eol, eol_date = _est_fin_de_vie(match.get("eol"))
                cycle = str(match.get("cycle", comp.version))
                derniere = str(match.get("latest", "")) or None
                statut = "ok"
            else:
                est_eol, eol_date, cycle = False, None, comp.version
                derniere = str(cycles[0].get("latest", "")) if cycles else None
                statut = "cycle_non_trouve"

        prio, justif = _priorite(est_eol, comp.exposition)
        resultats.append(
            {
                "produit": comp.produit,
                "libelle": comp.libelle,
                "version_installee": comp.version,
                "cycle": cycle,
                "eol_date": eol_date,
                "est_fin_de_vie": est_eol,
                "derniere_version": derniere,
                "serveur": comp.serveur,
                "exposition": comp.exposition,
                "priorite_maj": prio,
                "justification": justif,
                "statut_api": statut,
            }
        )

    resultats.sort(key=lambda r: (r["priorite_maj"], r["eol_date"] or "9999-99-99", r["produit"]))
    exporter_jsonl(resultats, DATA_DIR / "composants_eol.jsonl")
    return resultats