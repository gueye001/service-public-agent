from service_public_agent.graph import build_graph


def test_demarche_passe_par_la_recherche():
    graph = build_graph()

    resultat = graph.invoke({"question": "perte carte identite"})

    assert resultat["intention"] == "demarche"
    assert len(resultat["candidats"]) > 0
    assert resultat["statut"] == "repondu"
    assert resultat["nb_tentatives"] == 1


def test_hors_sujet_saute_la_recherche():
    graph = build_graph()

    resultat = graph.invoke({"question": "meteo"})

    assert resultat["intention"] == "hors_sujet"
    assert "candidats" not in resultat
    assert resultat["statut"] == "hors_sujet"


def test_erreur_corrigee_au_deuxieme_essai():
    graph = build_graph()

    resultat = graph.invoke({"question": "erreur carte identite"})

    assert resultat["statut"] == "repondu"
    assert resultat["nb_tentatives"] == 2


def test_echec_repete_mene_a_l_escalade():
    graph = build_graph()

    resultat = graph.invoke({"question": "impossible"})

    assert resultat["statut"] == "escalade"
    assert resultat["nb_tentatives"] == 2
