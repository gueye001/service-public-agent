import pytest
from langchain_core.documents import Document

from service_public_agent.nodes.analyse import AnalyseQuestion
from service_public_agent.nodes.selection import SelectionFiche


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


class SelectionneurParMotsCles:
    def invoke(self, messages):
        contenu = messages[-1][1]
        deuxieme_essai = "refusée" in contenu
        if "impossible" in contenu or ("erreur" in contenu and not deuxieme_essai):
            return SelectionFiche(fiche_id="fiche_inconnue", citation="")
        return SelectionFiche(fiche_id="fiche_1", citation="Texte de la fiche 1")


@pytest.fixture
def analyseur():
    return AnalyseurParMotsCles()


@pytest.fixture
def vector_store():
    return VectorStoreDeuxFiches()


@pytest.fixture
def selectionneur():
    return SelectionneurParMotsCles()


@pytest.fixture
def composants(analyseur, vector_store, selectionneur):
    return {
        "analyseur": analyseur,
        "vector_store": vector_store,
        "selectionneur": selectionneur,
    }
