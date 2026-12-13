"""Nœud de recherche : fiches candidates depuis la base vectorielle."""

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStore

from service_public_agent.config import settings
from service_public_agent.ingestion import NOM_COLLECTION
from service_public_agent.llm import get_embeddings
from service_public_agent.state import AgentState, FicheCandidate

MORCEAUX_PAR_FICHE = 10
MORCEAUX_GARDES_PAR_FICHE = 3


def regrouper_par_fiche(
    resultats: list[tuple[Document, float]], top_k: int
) -> list[FicheCandidate]:
    candidats: dict[str, FicheCandidate] = {}
    morceaux: dict[str, list[str]] = {}
    for document, distance in resultats:
        doc_id = document.metadata["doc_id"]
        if doc_id not in candidats:
            if len(candidats) == top_k:
                continue
            candidats[doc_id] = FicheCandidate(
                id=doc_id,
                titre=document.metadata["titre"],
                texte="",
                url=document.metadata["url"],
                score=1 - distance,
            )
            morceaux[doc_id] = []
        if len(morceaux[doc_id]) < MORCEAUX_GARDES_PAR_FICHE:
            morceaux[doc_id].append(document.page_content)
    for doc_id, candidat in candidats.items():
        candidat["texte"] = "\n\n".join(morceaux[doc_id])
    return list(candidats.values())


def retrieval_node(state: AgentState, vector_store: VectorStore) -> dict:
    resultats = vector_store.similarity_search_with_score(
        state["question_recherche"], k=settings.top_k * MORCEAUX_PAR_FICHE
    )
    return {"candidats": regrouper_par_fiche(resultats, settings.top_k)}


def creer_vector_store() -> VectorStore:
    return Chroma(
        collection_name=NOM_COLLECTION,
        persist_directory=settings.chroma_dir,
        embedding_function=get_embeddings(),
    )
