import json
import re
from datetime import date
from pathlib import Path
from bs4 import BeautifulSoup
from pydantic import ValidationError

from observatoire.config import DATA_DIR, DELAI_CERTFR
from observatoire.http_client import ClientHTTPPoli
from observatoire.models import AvisCertFR
from observatoire.storage import BaseObservatoire, exporter_jsonl

CERTFR_BASE = "https://www.cert.cyber.gouv.fr"
RE_REF = re.compile(r"CERTFR-\d{4}-AVI-\d+")
RE_CVE = re.compile(r"CVE-\d{4}-\d{4,7}")


def _collecter_references(http: ClientHTTPPoli, limite: int = 55, max_pages: int = 10) -> list[str]:
    """Parcourt /avis/ et /avis/page/N/ pour récupérer au moins `limite` références CERT-FR."""
    refs: list[str] = []
    vus: set[str] = set()

    for page_num in range(1, max_pages + 1):
        url = f"{CERTFR_BASE}/avis/" if page_num == 1 else f"{CERTFR_BASE}/avis/page/{page_num}/"
        resp = http.get(url, respecter_robots=True, delai_min=DELAI_CERTFR, compter_wouri=False)
        if resp.status_code != 200:
            break

        soup = BeautifulSoup(resp.text, "lxml")
        nouvelles = 0
        for a in soup.select("a[href*='/avis/CERTFR-']"):
            m = RE_REF.search(str(a.get("href", "")))
            if m and m.group(0) not in vus:
                vus.add(m.group(0))
                refs.append(m.group(0))
                nouvelles += 1
                if len(refs) >= limite:
                    return refs
        if nouvelles == 0:
            break

    return refs


def _extraire_avis(ref: str, data: dict, jour: str) -> AvisCertFR | None:
    """Extraction par règles déterministes depuis l'export JSON officiel CERT-FR."""
    titre = str(data.get("title", "")).strip()

    revisions = data.get("revisions") or []
    date_pub = str(revisions[0].get("revision_date", ""))[:10] if revisions else ""
    if not date_pub:
        date_pub = str(data.get("initial_release_date", ""))[:10]

    # Produits affectés
    produits: list[str] = []
    for item in data.get("affected_systems") or []:
        if isinstance(item, dict):
            desc = str(item.get("description", "")).strip()
            prod = item.get("product") or {}
            nom = str(prod.get("name", "")).strip() if isinstance(prod, dict) else ""
            val = desc or nom
            if val and val not in produits:
                produits.append(val)

    # Risques
    risques: list[str] = []
    for r in data.get("risks") or []:
        if isinstance(r, dict) and r.get("description"):
            txt = str(r["description"]).strip()
            if txt not in risques:
                risques.append(txt)

    # CVE (liste structurée + regex de secours sur tout l'avis)
    cves = {str(c["name"]).upper() for c in (data.get("cves") or []) if isinstance(c, dict) and c.get("name")}
    cves.update(RE_CVE.findall(json.dumps(data, ensure_ascii=False)))

    # Correctif (recherche dans solution / content / summary)
    correctif = ""
    for cle in ("solution", "solutions", "content", "summary"):
        val = data.get(cle)
        if isinstance(val, str) and val.strip():
            m = re.search(r"(?:Solution|Correctif)s?\s*:?\s*(.+)", val, re.IGNORECASE | re.DOTALL)
            if m:
                correctif = re.sub(r"\s+", " ", m.group(1)).strip()[:500]
                break
            if cle in ("solution", "solutions"):
                correctif = re.sub(r"\s+", " ", val).strip()[:500]
                break
    if not correctif and data.get("vendor_advisories"):
        correctif = "Se référer au bulletin de sécurité de l'éditeur."

    try:
        return AvisCertFR(
            reference=ref,
            titre=titre or ref,
            date_publication=date_pub,
            produits=produits,
            risques=risques,
            cve=sorted(cves),
            correctif=correctif,
            url=f"{CERTFR_BASE}/avis/{ref}/",
            collecte_le=jour,
        )
    except ValidationError:
        return None


def collecter_certfr(http: ClientHTTPPoli, db: BaseObservatoire, limite: int = 55) -> tuple[list[AvisCertFR], Path]:
    """Collecte au moins `limite` avis CERT-FR, stocke en SQLite/JSONL et tire 15 fiches pour vérification."""
    jour = date.today().isoformat()
    refs = _collecter_references(http, limite=limite)

    avis_list: list[AvisCertFR] = []
    for i, ref in enumerate(refs, 1):
        url_json = f"{CERTFR_BASE}/avis/{ref}/json/"
        try:
            resp = http.get(url_json, respecter_robots=True, delai_min=DELAI_CERTFR, compter_wouri=False)
            if resp.status_code != 200:
                continue
            avis = _extraire_avis(ref, resp.json(), jour)
            if avis:
                avis_list.append(avis)
        except Exception:
            continue

        if i % 15 == 0 or i == len(refs):
            print(f"  CERT-FR : {i}/{len(refs)} avis traités ({len(avis_list)} valides)")

    db.sauver_avis_certfr(avis_list)
    exporter_jsonl(avis_list, DATA_DIR / "avis_certfr.jsonl")

    # Tirage reproductible de 15 fiches pour la vérification manuelle IABD
    echantillon_path = DATA_DIR / "certfr_echantillon_15.json"
    pas = max(1, len(avis_list) // 15) if avis_list else 1
    echantillon = [a.model_dump() for a in avis_list[::pas][:15]]
    echantillon_path.write_text(json.dumps(echantillon, ensure_ascii=False, indent=2), encoding="utf-8")

    return avis_list, echantillon_path