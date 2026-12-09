from langchain_core.documents import Document

from service_public_agent.nodes.retrieval import construire_filtre, regrouper_par_fiche


def test_theme_connu_donne_un_filtre():
    assert construire_filtre("logement") == {"theme_logement": True}


def test_theme_autre_ne_filtre_pas():
    assert construire_filtre("autre") is None


def test_theme_absent_ne_filtre_pas():
    assert construire_filtre(None) is None


def resultat(doc_id, distance, texte="Texte."):
    metadata = {
        "doc_id": doc_id,
        "titre": f"Titre {doc_id}",
        "url": f"https://exemple.fr/{doc_id}",
    }
    return Document(page_content=texte, metadata=metadata), distance


def test_garde_le_meilleur_morceau_de_chaque_fiche():
    resultats = [
        resultat("F1", 0.1, "Meilleur morceau."),
        resultat("F1", 0.2, "Autre morceau."),
        resultat("F2", 0.3),
    ]
    candidats = regrouper_par_fiche(resultats, top_k=5)
    assert [candidat["id"] for candidat in candidats] == ["F1", "F2"]
    assert candidats[0]["texte"] == "Meilleur morceau."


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
