from langchain_core.documents import Document

from service_public_agent.config import settings
from service_public_agent.nodes.retrieval import (
    MORCEAUX_GARDES_PAR_FICHE,
    MORCEAUX_PAR_FICHE,
    regrouper_par_fiche,
    retrieval_node,
)


def resultat(doc_id, distance, texte="Texte."):
    metadata = {
        "doc_id": doc_id,
        "titre": f"Titre {doc_id}",
        "url": f"https://exemple.fr/{doc_id}",
    }
    return Document(page_content=texte, metadata=metadata), distance


def test_reunit_les_meilleurs_morceaux_de_chaque_fiche():
    resultats = [
        resultat("F1", 0.1, "Meilleur morceau."),
        resultat("F1", 0.2, "Autre morceau."),
        resultat("F2", 0.3),
    ]
    candidats = regrouper_par_fiche(resultats, top_k=5)
    assert [candidat["id"] for candidat in candidats] == ["F1", "F2"]
    assert candidats[0]["texte"] == "Meilleur morceau.\n\nAutre morceau."


def test_limite_le_nombre_de_morceaux_par_fiche():
    resultats = [resultat("F1", 0.1 * rang, f"Morceau {rang}.") for rang in range(1, 6)]
    texte = regrouper_par_fiche(resultats, top_k=5)[0]["texte"]
    assert texte == "\n\n".join(
        f"Morceau {rang}." for rang in range(1, MORCEAUX_GARDES_PAR_FICHE + 1)
    )


def test_garde_les_morceaux_classes_apres_la_derniere_fiche():
    resultats = [
        resultat("F1", 0.1, "A."),
        resultat("F2", 0.2, "B."),
        resultat("F3", 0.3, "C."),
        resultat("F1", 0.4, "D."),
    ]
    candidats = regrouper_par_fiche(resultats, top_k=2)
    assert [candidat["id"] for candidat in candidats] == ["F1", "F2"]
    assert candidats[0]["texte"] == "A.\n\nD."


def test_limite_le_nombre_de_fiches():
    resultats = [resultat("F1", 0.1), resultat("F2", 0.2), resultat("F3", 0.3)]
    assert len(regrouper_par_fiche(resultats, top_k=2)) == 2


def test_score_est_un_moins_la_distance():
    candidats = regrouper_par_fiche([resultat("F1", 0.25)], top_k=5)
    assert candidats[0]["score"] == 0.75


def test_construit_une_fiche_candidate_complete():
    candidat = regrouper_par_fiche([resultat("F1", 0.25)], top_k=5)[0]
    assert candidat["titre"] == "Titre F1"
    assert candidat["url"] == "https://exemple.fr/F1"


def test_aucun_resultat_donne_une_liste_vide():
    assert regrouper_par_fiche([], top_k=5) == []


class FauxVectorStore:
    def __init__(self, resultats):
        self.resultats = resultats
        self.appel = None

    def similarity_search_with_score(self, requete, k, filter=None):
        self.appel = {"requete": requete, "k": k, "filter": filter}
        return self.resultats


def test_retrieval_cherche_la_question_sans_filtre():
    vector_store = FauxVectorStore([])
    retrieval_node(
        {"question_recherche": "perte passeport", "theme": "papiers"}, vector_store
    )
    assert vector_store.appel["requete"] == "perte passeport"
    assert vector_store.appel["filter"] is None


def test_retrieval_demande_plus_de_morceaux_que_de_fiches():
    vector_store = FauxVectorStore([])
    retrieval_node({"question_recherche": "question"}, vector_store)
    assert vector_store.appel["k"] == settings.top_k * MORCEAUX_PAR_FICHE


def test_retrieval_renvoie_les_fiches_regroupees():
    vector_store = FauxVectorStore(
        [resultat("F1", 0.1), resultat("F1", 0.2), resultat("F2", 0.3)]
    )
    etat = retrieval_node({"question_recherche": "question"}, vector_store)
    assert [candidat["id"] for candidat in etat["candidats"]] == ["F1", "F2"]
