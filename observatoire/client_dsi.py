import re
import time
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse
import pdfplumber
from playwright.sync_api import sync_playwright

from observatoire.config import (
    BASE_URL, DATA_DIR, DELAI_WOURI, FACTURES_DIR,
    MATRICULE, MOT_DE_PASSE, ROUTES, SELECTEURS, USER_AGENT,
)
from observatoire.models import ComposantSI, Facture, LigneFacture
from observatoire.storage import BaseObservatoire, exporter_jsonl


def _entier(texte: str) -> int:
    chiffres = re.sub(r"[^\d]", "", texte or "")
    return int(chiffres) if chiffres else 0


def parser_facture_pdf(pdf_path: Path, numero_defaut: str = "") -> Facture:
    """Extrait les lignes, le total TTC affiché et le jeton de contrôle d'une facture PDF."""
    textes = []
    lignes: list[LigneFacture] = []

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            textes.append(page.extract_text() or "")
            for table in page.extract_tables() or []:
                for row in table:
                    if not row or len(row) < 5:
                        continue
                    isbn = (row[0] or "").strip()
                    if not isbn or isbn.upper() == "ISBN" or len(re.sub(r"[^0-9Xx]", "", isbn)) < 10:
                        continue
                    lignes.append(
                        LigneFacture(
                            numero_facture=numero_defaut,
                            isbn=isbn,
                            titre=(row[1] or "").replace("\n", " ").strip(),
                            quantite=_entier(row[2]),
                            prix_unitaire=_entier(row[3]),
                            total_ligne=_entier(row[4]),
                        )
                    )

    complet = "\n".join(textes)
    m_num = re.search(r"Facture\s+n°\s*([A-Za-z0-9-]+)\s+du\s+([0-9-]+)", complet)
    numero = m_num.group(1) if m_num else numero_defaut
    date_f = m_num.group(2) if m_num else ""
    for l in lignes:
        l.numero_facture = numero

    m_client = re.search(r"Client\s*:\s*(.+)", complet)
    m_total = re.search(r"Total\s+TTC\s*:\s*([0-9\s\u202f]+)\s*FCFA", complet)
    m_ctrl = re.search(r"Contr[oô]le\s*:\s*([a-fA-F0-9]{8,32})", complet)

    total_affiche = _entier(m_total.group(1)) if m_total else 0
    somme_lignes = sum(l.total_ligne for l in lignes)

    return Facture(
        numero=numero,
        date_facture=date_f,
        client=m_client.group(1).strip() if m_client else "",
        total_affiche=total_affiche,
        somme_lignes=somme_lignes,
        ecart_total=total_affiche - somme_lignes,
        jeton_controle=m_ctrl.group(1).strip() if m_ctrl else "",
        lignes=lignes,
    )


def _sauver_jeton_page(page, db: BaseObservatoire, jour: str) -> None:
    loc = page.locator(SELECTEURS["meta_controle"])
    if loc.count() > 0:
        jeton = loc.first.get_attribute("content") or ""
        p = urlparse(page.url)
        chemin = p.path + (f"?{p.query}" if p.query else "")
        db.sauver_controle(chemin, jeton, jour)


def collecter_client_et_dsi(db: BaseObservatoire) -> dict:
    """Connexion Playwright, factures PDF, inventaire (interception API JS) et journaux DSI."""
    jour = date.today().isoformat()
    FACTURES_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    nb_req = 0
    nb_429 = 0
    api_data = None
    api_chemin = ""

    def _get_poli(context, url: str):
        nonlocal nb_req, nb_429
        for _ in range(4):
            time.sleep(DELAI_WOURI)
            resp = context.request.get(url)
            nb_req += 1
            if resp.status == 429:
                nb_429 += 1
                time.sleep(max(float(resp.headers.get("retry-after", "2")), 2.0))
                continue
            return resp
        raise RuntimeError(f"Échec 429 répété sur {url}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(user_agent=USER_AGENT)
        page = context.new_page()

        def on_response(response):
            nonlocal nb_req, nb_429, api_data, api_chemin
            path = urlparse(response.url).path
            if not path.startswith("/static"):
                nb_req += 1
                if response.status == 429:
                    nb_429 += 1
            if "/dsi/api/" in path and response.status == 200:
                try:
                    api_data = response.json()
                    api_chemin = path
                except Exception:
                    pass

        page.on("response", on_response)

        # 1. Connexion
        page.goto(urljoin(BASE_URL, ROUTES["connexion"]), wait_until="networkidle")
        _sauver_jeton_page(page, db, jour)
        time.sleep(DELAI_WOURI)

        page.fill(SELECTEURS["input_matricule"], MATRICULE)
        page.fill(SELECTEURS["input_mdp"], MOT_DE_PASSE)
        page.click(SELECTEURS["btn_connexion"])
        page.wait_for_url(f"**{ROUTES['compte']}*", timeout=10000)
        _sauver_jeton_page(page, db, jour)

        # 2. Catégorie suivie et factures PDF
        categorie_suivie = page.locator(SELECTEURS["categorie_suivie"]).first.inner_text().strip()
        liens_pdf = page.locator(SELECTEURS["liens_factures"]).evaluate_all(
            "els => els.map(e => e.getAttribute('href'))"
        )

        factures: list[Facture] = []
        for href in liens_pdf:
            if not href:
                continue
            url_pdf = urljoin(BASE_URL, href)
            num = Path(urlparse(url_pdf).path).stem
            resp = _get_poli(context, url_pdf)
            if resp.status == 200:
                dest = FACTURES_DIR / f"{num}.pdf"
                dest.write_bytes(resp.body())
                f = parser_facture_pdf(dest, numero_defaut=num)
                factures.append(f)
                if f.jeton_controle:
                    db.sauver_controle(urlparse(url_pdf).path, f.jeton_controle, jour)

        # 3. Inventaire du SI (page JS + interception de l'API JSON interne)
        time.sleep(DELAI_WOURI)
        page.goto(urljoin(BASE_URL, ROUTES["inventaire_page"]), wait_until="networkidle")
        page.wait_for_selector("table.inventaire", timeout=10000)
        _sauver_jeton_page(page, db, jour)

        composants: list[ComposantSI] = []
        if api_data:
            jeton_api = api_data.get("controle") or api_data.get("meta", {}).get("controle", "")
            if jeton_api and api_chemin:
                db.sauver_controle(api_chemin, jeton_api, jour)
            bruts = api_data.get("composants") or api_data.get("data", {}).get("items", [])
            for c in bruts:
                composants.append(
                    ComposantSI(
                        produit=c.get("produit") or c.get("nom", ""),
                        libelle=c.get("libelle") or c.get("description", ""),
                        version=c.get("version") or c.get("version_installee", ""),
                        serveur=c.get("serveur") or c.get("hote", ""),
                        exposition=c.get("exposition") or c.get("zone", ""),
                    )
                )

        # 4. Téléchargement des deux journaux DSI
        chemin_inc = DATA_DIR / "incident-2026-11-03.log"
        chemin_inc.write_text(_get_poli(context, urljoin(BASE_URL, ROUTES["log_incident"])).text(), encoding="utf-8")

        chemin_me = DATA_DIR / "mes-acces.log"
        chemin_me.write_text(_get_poli(context, urljoin(BASE_URL, ROUTES["log_mes_acces"])).text(), encoding="utf-8")

        cookies = {c["name"]: c["value"] for c in context.cookies()}
        browser.close()

    db.sauver_factures(factures)
    db.sauver_inventaire(composants)
    exporter_jsonl(factures, DATA_DIR / "factures.jsonl")
    exporter_jsonl(composants, DATA_DIR / "inventaire_si.jsonl")

    return {
        "categorie_suivie": categorie_suivie,
        "factures": factures,
        "inventaire": composants,
        "log_incident": chemin_inc,
        "log_mes_acces": chemin_me,
        "api_detectee": api_chemin,
        "nb_requetes": nb_req,
        "nb_429": nb_429,
        "session_cookie": cookies.get("session_wouri", ""),
    }