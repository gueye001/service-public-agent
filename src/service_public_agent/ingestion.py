"""Préparation des fiches du dataset service-public pour la base vectorielle."""

import json
from collections.abc import Iterable
from itertools import batched

from chromadb import Collection

from service_public_agent.state import Theme

TAILLE_LOT = 1000
NOM_COLLECTION = "fiches"

THEMES_OFFICIELS: dict[str, Theme] = {
    "Papiers - Citoyenneté - Élections": "papiers",
    "Famille - Scolarité": "famille",
    "Social - Santé": "social_sante",
    "Travail - Formation": "travail",
    "Logement": "logement",
    "Transports - Mobilité": "transports",
    "Argent - Impôts - Consommation": "argent_impots",
    "Justice": "justice",
    "Étranger - Europe": "etranger",
    "Loisirs - Sports - Culture": "loisirs",
    "Associations, fondations et fonds de dotation": "associations",
}


def convertir_themes(texte: str | None) -> list[Theme]:
    if not texte:
        return ["autre"]
    themes = [theme for nom, theme in THEMES_OFFICIELS.items() if nom in texte]
    return themes or ["autre"]


def est_pour_particuliers(audience: str | None) -> bool:
    return "Particuliers" in (audience or "")


def preparer_ligne(ligne: dict) -> dict:
    themes = {f"theme_{theme}": True for theme in convertir_themes(ligne["theme"])}
    return {
        "id": ligne["chunk_id"],
        "document": ligne["text"],
        "embedding": json.loads(ligne["embeddings_bge-m3"]),
        "metadata": {
            "doc_id": ligne["doc_id"],
            "titre": ligne["title"],
            "url": ligne["url"],
            **themes,
        },
    }


def remplir_collection(
    collection: Collection, lignes: Iterable[dict], taille_lot: int = TAILLE_LOT
) -> int:
    entrees = (
        preparer_ligne(ligne)
        for ligne in lignes
        if est_pour_particuliers(ligne["audience"])
    )
    total = 0
    for lot in batched(entrees, taille_lot):
        collection.upsert(
            ids=[entree["id"] for entree in lot],
            embeddings=[entree["embedding"] for entree in lot],
            documents=[entree["document"] for entree in lot],
            metadatas=[entree["metadata"] for entree in lot],
        )
        total += len(lot)
    return total
