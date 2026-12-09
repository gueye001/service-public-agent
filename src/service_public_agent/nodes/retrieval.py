"""Nœud de recherche : fiches candidates depuis la base vectorielle."""

from langchain_core.documents import Document

from service_public_agent.state import FicheCandidate, Theme


def construire_filtre(theme: Theme | None) -> dict | None:
    if theme is None or theme == "autre":
        return None
    return {f"theme_{theme}": True}


def regrouper_par_fiche(
    resultats: list[tuple[Document, float]], top_k: int
) -> list[FicheCandidate]:
    candidats: dict[str, FicheCandidate] = {}
    for document, distance in resultats:
        doc_id = document.metadata["doc_id"]
        if doc_id in candidats:
            continue
        candidats[doc_id] = FicheCandidate(
            id=doc_id,
            titre=document.metadata["titre"],
            texte=document.page_content,
            url=document.metadata["url"],
            score=1 - distance,
        )
        if len(candidats) == top_k:
            break
    return list(candidats.values())
