from observatoire.models import Facture, Livre


def _norm_isbn(isbn: str) -> str:
    return isbn.replace("-", "").strip().upper()


def rapprocher_factures_catalogue(factures: list[Facture], livres: list[Livre]) -> dict:
    """Rapproche chaque ligne de facture du catalogue par ISBN."""
    index = {_norm_isbn(l.isbn): l for l in livres}
    ecarts_prix = []
    ecarts_totaux = []
    isbn_inconnus = []
    nb_lignes = 0

    for f in factures:
        if f.total_affiche != f.somme_lignes:
            ecarts_totaux.append(
                {
                    "facture": f.numero,
                    "date": f.date_facture,
                    "total_affiche": f.total_affiche,
                    "somme_lignes": f.somme_lignes,
                    "ecart": f.total_affiche - f.somme_lignes,
                }
            )

        for ligne in f.lignes:
            nb_lignes += 1
            livre = index.get(_norm_isbn(ligne.isbn))
            if not livre:
                isbn_inconnus.append({"facture": f.numero, "isbn": ligne.isbn, "titre": ligne.titre})
                continue

            if ligne.prix_unitaire != livre.prix:
                ecart_u = ligne.prix_unitaire - livre.prix
                ecarts_prix.append(
                    {
                        "facture": f.numero,
                        "isbn": ligne.isbn,
                        "titre": livre.titre,
                        "quantite": ligne.quantite,
                        "prix_facture": ligne.prix_unitaire,
                        "prix_catalogue": livre.prix,
                        "ecart_unitaire": ecart_u,
                        "ecart_ligne": ecart_u * ligne.quantite,
                    }
                )

    return {
        "nb_factures": len(factures),
        "nb_lignes": nb_lignes,
        "ecarts_prix": ecarts_prix,
        "ecarts_totaux": ecarts_totaux,
        "isbn_inconnus": isbn_inconnus,
    }