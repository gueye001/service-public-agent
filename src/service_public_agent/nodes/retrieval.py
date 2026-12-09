"""Nœud de recherche : fiches candidates depuis la base vectorielle."""

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStore

from service_public_agent.config import settings
from service_public_agent.ingestion import NOM_COLLECTION
from service_public_agent.llm import get_embeddings
from service_public_agent.state import AgentState, FicheCandidate

MORCEAUX_PAR_FICHE = 10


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
