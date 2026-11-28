import re
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class Livre(BaseModel):
    """Fiche livre validée du catalogue Librairie Wouri (Mission 2)."""
    isbn: str = Field(..., min_length=10, max_length=20)
    titre: str = Field(..., min_length=1)
    auteur: str = Field(..., min_length=1)
    categorie: str = Field(..., min_length=1)
    prix: int = Field(..., gt=0)                # en FCFA, strictement positif
    stock_quantite: int = Field(..., ge=0)      # >= 0
    en_stock: bool
    note: int = Field(..., ge=1, le=5)          # entre 1 et 5
    parution: str = ""
    slug: str = Field(..., min_length=1)
    url: str = Field(..., min_length=1)
    collecte_le: str                            # date ISO YYYY-MM-DD
    jeton_controle: str = Field(..., min_length=8)

    @field_validator("isbn")
    @classmethod
    def verifier_isbn(cls, v: str) -> str:
        propre = re.sub(r"[^0-9Xx-]", "", v).strip()
        if len(propre.replace("-", "")) not in (10, 13):
            raise ValueError(f"ISBN invalide : {v!r}")
        return propre


class LigneFacture(BaseModel):
    """Une ligne d'une facture PDF (Mission 3)."""
    numero_facture: str
    isbn: str
    titre: str
    quantite: int = Field(..., gt=0)
    prix_unitaire: int = Field(..., gt=0)
    total_ligne: int = Field(..., gt=0)


class Facture(BaseModel):
    """Facture PDF complète (Mission 3 & 4)."""
    numero: str
    date_facture: str
    client: str
    total_affiche: int = Field(..., ge=0)
    somme_lignes: int = Field(..., ge=0)
    ecart_total: int = 0
    jeton_controle: str = ""
    lignes: list[LigneFacture] = Field(default_factory=list)


class ComposantSI(BaseModel):
    """Logiciel de l'inventaire DSI (Mission 3)."""
    produit: str
    libelle: str
    version: str
    serveur: str
    exposition: str


class AvisCertFR(BaseModel):
    """Avis de sécurité CERT-FR structuré (Volet IA - IABD)."""
    reference: str = Field(..., pattern=r"^CERTFR-\d{4}-AVI-\d+$")
    titre: str = Field(..., min_length=3)
    date_publication: str = ""
    produits: list[str] = Field(default_factory=list)
    risques: list[str] = Field(default_factory=list)
    cve: list[str] = Field(default_factory=list)
    correctif: str = ""
    url: str = Field(..., min_length=10)
    collecte_le: str = ""