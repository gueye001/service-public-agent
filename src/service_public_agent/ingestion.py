"""Préparation des fiches du dataset service-public pour la base vectorielle."""

import json

from service_public_agent.state import Theme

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
