import json
import sqlite3
from pathlib import Path
from typing import Iterable, Sequence
from pydantic import BaseModel

from observatoire.config import DB_PATH
from observatoire.models import AvisCertFR, ComposantSI, Facture, Livre

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS controles (
    chemin TEXT NOT NULL,
    jeton TEXT NOT NULL,
    jour TEXT NOT NULL,
    PRIMARY KEY (chemin, jour)
);

CREATE TABLE IF NOT EXISTS livres (
    isbn TEXT PRIMARY KEY,
    titre TEXT NOT NULL,
    auteur TEXT NOT NULL,
    categorie TEXT NOT NULL,
    prix INTEGER NOT NULL,
    stock_quantite INTEGER NOT NULL,
    en_stock INTEGER NOT NULL,
    note INTEGER NOT NULL,
    parution TEXT,
    slug TEXT NOT NULL,
    url TEXT NOT NULL,
    collecte_le TEXT NOT NULL,
    jeton_controle TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS rejets_catalogue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL,
    raison TEXT NOT NULL,
    collecte_le TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS factures (
    numero TEXT PRIMARY KEY,
    date_facture TEXT NOT NULL,
    client TEXT NOT NULL,
    total_affiche INTEGER NOT NULL,
    somme_lignes INTEGER NOT NULL,
    ecart_total INTEGER NOT NULL,
    jeton_controle TEXT
);

CREATE TABLE IF NOT EXISTS lignes_factures (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    numero_facture TEXT NOT NULL,
    isbn TEXT NOT NULL,
    titre TEXT NOT NULL,
    quantite INTEGER NOT NULL,
    prix_unitaire INTEGER NOT NULL,
    total_ligne INTEGER NOT NULL,
    FOREIGN KEY (numero_facture) REFERENCES factures(numero)
);

CREATE TABLE IF NOT EXISTS inventaire_si (
    produit TEXT NOT NULL,
    libelle TEXT NOT NULL,
    version TEXT NOT NULL,
    serveur TEXT NOT NULL,
    exposition TEXT NOT NULL,
    PRIMARY KEY (produit, serveur)
);

CREATE TABLE IF NOT EXISTS avis_certfr (
    reference TEXT PRIMARY KEY,
    titre TEXT NOT NULL,
    date_publication TEXT,
    produits_json TEXT NOT NULL,
    risques_json TEXT NOT NULL,
    cve_json TEXT NOT NULL,
    correctif TEXT,
    url TEXT NOT NULL,
    collecte_le TEXT
);
"""


class BaseObservatoire:
    """Gestionnaire SQLite pour l'observatoire."""

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.init_schema()

    def init_schema(self) -> None:
        self.conn.executescript(SCHEMA_SQL)
        self.conn.commit()

    def reset(self) -> None:
        """Vide complètement la base et recrée les tables (épreuve 1 de soutenance)."""
        tables = [
            "controles", "livres", "rejets_catalogue",
            "lignes_factures", "factures", "inventaire_si", "avis_certfr",
        ]
        for t in tables:
            self.conn.execute(f"DROP TABLE IF EXISTS {t}")
        self.conn.commit()
        self.init_schema()

    def close(self) -> None:
        self.conn.close()

    def sauver_controle(self, chemin: str, jeton: str, jour: str) -> None:
        if not jeton:
            return
        self.conn.execute(
            "INSERT OR REPLACE INTO controles (chemin, jeton, jour) VALUES (?, ?, ?)",
            (chemin, jeton, jour),
        )
        self.conn.commit()

    def sauver_livres(self, livres: Sequence[Livre]) -> None:
        self.conn.executemany(
            """
            INSERT OR REPLACE INTO livres
            (isbn, titre, auteur, categorie, prix, stock_quantite, en_stock,
             note, parution, slug, url, collecte_le, jeton_controle)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    l.isbn, l.titre, l.auteur, l.categorie, l.prix, l.stock_quantite,
                    1 if l.en_stock else 0, l.note, l.parution, l.slug, l.url,
                    l.collecte_le, l.jeton_controle,
                )
                for l in livres
            ],
        )
        self.conn.commit()

    def sauver_rejet(self, url: str, raison: str, jour: str) -> None:
        self.conn.execute(
            "INSERT INTO rejets_catalogue (url, raison, collecte_le) VALUES (?, ?, ?)",
            (url, raison, jour),
        )
        self.conn.commit()

    def sauver_factures(self, factures: Sequence[Facture]) -> None:
        self.conn.execute("DELETE FROM lignes_factures")
        self.conn.execute("DELETE FROM factures")
        for f in factures:
            self.conn.execute(
                """
                INSERT INTO factures
                (numero, date_facture, client, total_affiche, somme_lignes, ecart_total, jeton_controle)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (f.numero, f.date_facture, f.client, f.total_affiche, f.somme_lignes, f.ecart_total, f.jeton_controle),
            )
            self.conn.executemany(
                """
                INSERT INTO lignes_factures
                (numero_facture, isbn, titre, quantite, prix_unitaire, total_ligne)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [(l.numero_facture, l.isbn, l.titre, l.quantite, l.prix_unitaire, l.total_ligne) for l in f.lignes],
            )
        self.conn.commit()

    def sauver_inventaire(self, composants: Sequence[ComposantSI]) -> None:
        self.conn.execute("DELETE FROM inventaire_si")
        self.conn.executemany(
            "INSERT OR REPLACE INTO inventaire_si (produit, libelle, version, serveur, exposition) VALUES (?, ?, ?, ?, ?)",
            [(c.produit, c.libelle, c.version, c.serveur, c.exposition) for c in composants],
        )
        self.conn.commit()

    def sauver_avis_certfr(self, avis_list: Sequence[AvisCertFR]) -> None:
        self.conn.executemany(
            """
            INSERT OR REPLACE INTO avis_certfr
            (reference, titre, date_publication, produits_json, risques_json, cve_json, correctif, url, collecte_le)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    a.reference, a.titre, a.date_publication,
                    json.dumps(a.produits, ensure_ascii=False),
                    json.dumps(a.risques, ensure_ascii=False),
                    json.dumps(a.cve, ensure_ascii=False),
                    a.correctif, a.url, a.collecte_le,
                )
                for a in avis_list
            ],
        )
        self.conn.commit()


def exporter_jsonl(elements: Iterable[BaseModel | dict], chemin: Path) -> int:
    """Exporte une liste d'objets Pydantic ou dicts en JSON Lines (.jsonl)."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with chemin.open("w", encoding="utf-8") as f:
        for el in elements:
            obj = el.model_dump() if isinstance(el, BaseModel) else el
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")
            n += 1
    return n