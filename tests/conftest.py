import pytest
from langchain_core.documents import Document

from service_public_agent.nodes.analyse import AnalyseQuestion


class AnalyseurParMotsCles:
    def invoke(self, messages):
        question = messages[-1][1]
        if "meteo" in question:
            return AnalyseQuestion(intention="hors_sujet", theme="autre")
        if "papiers" in question:
            return AnalyseQuestion(intention="vague", theme="papiers")
        return AnalyseQuestion(intention="demarche", theme="papiers")


class VectorStoreDeuxFiches:
    def similarity_search_with_score(self, requete, k, filter=None):
        return [
            (
                Document(
                    page_content=f"Texte de la fiche {numero}",
                    metadata={
                        "doc_id": f"fiche_{numero}",
                        "titre": f"Titre de la fiche {numero}",
                        "url": f"https://www.service-public.fr/fiche_{numero}",
                    },
                ),
                0.1 * numero,
            )
            for numero in (1, 2)
        ]


@pytest.fixture
def analyseur():
    return AnalyseurParMotsCles()


@pytest.fixture
def vector_store():
    return VectorStoreDeuxFiches()
