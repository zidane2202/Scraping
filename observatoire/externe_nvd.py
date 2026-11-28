from observatoire.config import DATA_DIR, DELAI_NVD, NVD_API_KEY
from observatoire.http_client import ClientHTTPPoli
from observatoire.models import ComposantSI
from observatoire.storage import exporter_jsonl

NVD_URL = "https://services.nvd.nist.gov/rest/json/cves/2.0"


def _extraire_cvss(metrics: dict) -> tuple[float | None, str]:
    for cle in ("cvssMetricV31", "cvssMetricV30", "cvssMetricV40"):
        entries = metrics.get(cle)
        if entries:
            data = entries[0].get("cvssData", {})
            score = data.get("baseScore")
            sev = data.get("baseSeverity") or entries[0].get("baseSeverity") or "INCONNUE"
            return (float(score) if score is not None else None), str(sev).upper()
    return None, "INCONNUE"


def collecter_nvd(
    composants: list[ComposantSI],
    http: ClientHTTPPoli,
    par_composant: int = 5,
) -> list[dict]:
    """Interroge l'API NVD (NIST) avec respect strict du délai (6,2 s sans clé API)."""
    headers = {"apiKey": NVD_API_KEY} if NVD_API_KEY else None
    vulns: list[dict] = []

    for comp in composants:
        params = {
            "keywordSearch": comp.produit,
            "cvssV3Severity": "CRITICAL",
            "resultsPerPage": par_composant,
        }
        try:
            resp = http.get(
                NVD_URL,
                params=params,
                headers=headers,
                respecter_robots=False,
                delai_min=DELAI_NVD,
                compter_wouri=False,
            )
            if resp.status_code != 200:
                continue
            payload = resp.json()
        except Exception as exc:
            print(f"  [NVD] Erreur sur {comp.produit} : {exc}")
            continue

        for item in payload.get("vulnerabilities", []):
            cve = item.get("cve", {})
            cve_id = cve.get("id", "")
            if not cve_id:
                continue
            score, sev = _extraire_cvss(cve.get("metrics", {}))
            descs = cve.get("descriptions", [])
            desc = next((d["value"] for d in descs if d.get("lang") == "en"), "")[:300]
            vulns.append(
                {
                    "cve_id": cve_id,
                    "composant": comp.libelle,
                    "version": comp.version,
                    "serveur": comp.serveur,
                    "exposition": comp.exposition,
                    "cvss_score": score,
                    "severite": sev,
                    "date_publication": str(cve.get("published", ""))[:10],
                    "description": desc,
                }
            )

    vulns.sort(key=lambda v: (-(v["cvss_score"] or 0.0), v["cve_id"]))
    exporter_jsonl(vulns, DATA_DIR / "vulnerabilites_nvd.jsonl")
    return vulns