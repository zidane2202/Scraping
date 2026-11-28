import json
import re
from datetime import date
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from pydantic import ValidationError

from observatoire.config import BASE_URL, DATA_DIR, ROUTES, SELECTEURS
from observatoire.http_client import ClientHTTPPoli
from observatoire.models import Livre
from observatoire.storage import BaseObservatoire, exporter_jsonl


def _extraire_jeton(soup: BeautifulSoup) -> str:
    tag = soup.select_one(SELECTEURS["meta_controle"])
    return str(tag["content"]).strip() if tag and tag.get("content") else ""


def _extraire_note(carte: BeautifulSoup) -> int:
    p_note = carte.select_one(SELECTEURS["note_livre"])
    if not p_note:
        return 3
    m = re.search(r"(\d+)\s*sur\s*5", str(p_note.get("aria-label", "")))
    if m:
        return int(m.group(1))
    for cls in p_note.get("class", []):
        m2 = re.match(r"note-(\d+)", cls)
        if m2:
            return int(m2.group(1))
    return 3


def _slug_depuis_url(url: str) -> str:
    dernier = urlparse(url).path.rstrip("/").split("/")[-1]
    return dernier[:-5] if dernier.endswith(".html") else dernier


def _parser_fiche(html: str, url: str, note: int, jour: str) -> tuple[dict, str]:
    soup = BeautifulSoup(html, "lxml")
    jeton = _extraire_jeton(soup)

    data = {
        "url": url,
        "slug": _slug_depuis_url(url),
        "note": note,
        "collecte_le": jour,
        "jeton_controle": jeton,
        "parution": "",
        "stock_quantite": 0,
        "en_stock": False,
    }

    # 1. Données structurées JSON-LD
    ld_tag = soup.select_one(SELECTEURS["json_ld"])
    if ld_tag and ld_tag.string:
        try:
            ld = json.loads(ld_tag.string)
            data["titre"] = str(ld.get("name", "")).strip()
            auteur = ld.get("author", {})
            data["auteur"] = str(auteur.get("name", "") if isinstance(auteur, dict) else auteur).strip()
            data["isbn"] = str(ld.get("isbn", "")).strip()
            data["categorie"] = str(ld.get("genre", "")).strip()
            offers = ld.get("offers", {})
            if isinstance(offers, dict):
                if offers.get("price") is not None:
                    data["prix"] = int(offers["price"])
                data["en_stock"] = "InStock" in str(offers.get("availability", ""))
        except json.JSONDecodeError:
            pass

    # 2. Complément depuis la table HTML (stock exact et date de parution)
    infos = {}
    for row in soup.select(SELECTEURS["infos_lignes"]):
        th, td = row.find("th"), row.find("td")
        if th and td:
            infos[th.get_text(strip=True).lower()] = td.get_text(strip=True)

    if "parution" in infos:
        data["parution"] = infos["parution"].replace("Publié le ", "").strip()

    dispo = infos.get("disponibilité", "")
    if "rupture" in dispo.lower():
        data["en_stock"] = False
        data["stock_quantite"] = 0
    else:
        m_stock = re.search(r"\((\d+)\s+disponibles?\)", dispo)
        if m_stock:
            data["stock_quantite"] = int(m_stock.group(1))
            data["en_stock"] = data["stock_quantite"] > 0
        elif data["en_stock"]:
            data["stock_quantite"] = 1

    return data, jeton


def collecter_catalogue(
    http: ClientHTTPPoli,
    db: BaseObservatoire,
    *,
    max_pages: int | None = None,
    max_livres: int | None = None,
) -> tuple[list[Livre], int]:
    """Collecte les 20 pages du catalogue et toutes les fiches livres."""
    jour = date.today().isoformat()
    url_courante = urljoin(BASE_URL + "/", ROUTES["catalogue_debut"].lstrip("/"))

    fiches_a_voir: list[tuple[str, int]] = []
    pages_lues = 0

    while url_courante:
        if max_pages is not None and pages_lues >= max_pages:
            break
        resp = http.get(url_courante, respecter_robots=True)
        resp.raise_for_status()
        pages_lues += 1

        soup = BeautifulSoup(resp.text, "lxml")
        parsed = urlparse(url_courante)
        chemin = parsed.path + (f"?{parsed.query}" if parsed.query else "")
        db.sauver_controle(chemin, _extraire_jeton(soup), jour)

        for carte in soup.select(SELECTEURS["carte_livre"]):
            lien = carte.select_one(SELECTEURS["lien_livre"])
            if lien and lien.get("href"):
                fiches_a_voir.append((urljoin(url_courante, str(lien["href"])), _extraire_note(carte)))

        suiv = soup.select_one(SELECTEURS["page_suivante"])
        url_courante = urljoin(url_courante, str(suiv["href"])) if suiv and suiv.get("href") else None

    if max_livres is not None:
        fiches_a_voir = fiches_a_voir[:max_livres]

    livres: list[Livre] = []
    nb_rejets = 0

    for i, (fiche_url, note) in enumerate(fiches_a_voir, 1):
        resp = http.get(fiche_url, respecter_robots=True)
        if resp.status_code != 200:
            db.sauver_rejet(fiche_url, f"HTTP {resp.status_code}", jour)
            nb_rejets += 1
            continue

        brut, jeton = _parser_fiche(resp.text, fiche_url, note, jour)
        db.sauver_controle(urlparse(fiche_url).path, jeton, jour)

        try:
            livres.append(Livre(**brut))
        except ValidationError as exc:
            db.sauver_rejet(fiche_url, str(exc), jour)
            nb_rejets += 1

        if i % 50 == 0 or i == len(fiches_a_voir):
            print(f"  Catalogue : {i}/{len(fiches_a_voir)} fiches traitées ({nb_rejets} rejets)")

    db.sauver_livres(livres)
    exporter_jsonl(livres, DATA_DIR / "livres.jsonl")
    return livres, nb_rejets


def calculer_stats_categorie(livres: list[Livre], categorie: str) -> dict:
    """Stats Mission 2 : nombre de titres, prix moyen, ruptures, top 3 (note desc, prix asc)."""
    selection = [l for l in livres if l.categorie.lower() == categorie.lower()]
    if not selection:
        return {"categorie": categorie, "nb_titres": 0, "prix_moyen": 0, "nb_ruptures": 0, "top3": []}

    top3 = sorted(selection, key=lambda l: (-l.note, l.prix, l.titre))[:3]
    return {
        "categorie": categorie,
        "nb_titres": len(selection),
        "prix_moyen": round(sum(l.prix for l in selection) / len(selection), 2),
        "nb_ruptures": sum(1 for l in selection if not l.en_stock),
        "top3": [{"titre": l.titre, "note": l.note, "prix": l.prix, "isbn": l.isbn} for l in top3],
    }