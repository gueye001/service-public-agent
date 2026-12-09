from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from service_public_agent.graph import build_graph


def test_demarche_passe_par_la_recherche(analyseur, vector_store):
    graph = build_graph(analyseur=analyseur, vector_store=vector_store)

    resultat = graph.invoke({"question": "perte carte identite"})

    assert resultat["intention"] == "demarche"
    assert len(resultat["candidats"]) > 0
    assert resultat["statut"] == "repondu"
    assert resultat["nb_tentatives"] == 1


def test_hors_sujet_saute_la_recherche(analyseur, vector_store):
    graph = build_graph(analyseur=analyseur, vector_store=vector_store)

    resultat = graph.invoke({"question": "meteo"})

    assert resultat["intention"] == "hors_sujet"
    assert "candidats" not in resultat
    assert resultat["statut"] == "hors_sujet"


def test_erreur_corrigee_au_deuxieme_essai(analyseur, vector_store):
    graph = build_graph(analyseur=analyseur, vector_store=vector_store)

    resultat = graph.invoke({"question": "erreur carte identite"})

    assert resultat["statut"] == "repondu"
    assert resultat["nb_tentatives"] == 2


def test_echec_repete_mene_a_l_escalade(analyseur, vector_store):
    graph = build_graph(analyseur=analyseur, vector_store=vector_store)

    resultat = graph.invoke({"question": "impossible"})

    assert resultat["statut"] == "escalade"
    assert resultat["nb_tentatives"] == 2


def test_question_vague_met_le_graphe_en_pause(analyseur, vector_store):
    graph = build_graph(
        checkpointer=InMemorySaver(), analyseur=analyseur, vector_store=vector_store
    )
    config = {"configurable": {"thread_id": "test-pause"}}

    resultat = graph.invoke({"question": "perdu mes papiers"}, config)

    assert resultat["intention"] == "vague"
    assert "__interrupt__" in resultat
    assert "statut" not in resultat


def test_reponse_utilisateur_reprend_le_graphe(analyseur, vector_store):
    graph = build_graph(
        checkpointer=InMemorySaver(), analyseur=analyseur, vector_store=vector_store
    )
    config = {"configurable": {"thread_id": "test-reprise"}}
    graph.invoke({"question": "perdu mes papiers"}, config)

    resultat = graph.invoke(Command(resume="carte d'identite"), config)

    assert resultat["precision_utilisateur"] == "carte d'identite"
    assert resultat["question_recherche"] == "perdu mes papiers carte d'identite"
    assert resultat["statut"] == "repondu"


def test_chaque_etape_est_chronometree(analyseur, vector_store):
    graph = build_graph(analyseur=analyseur, vector_store=vector_store)

    resultat = graph.invoke({"question": "perte carte identite"})

    assert set(resultat["timings"]) == {
        "analyse",
        "retrieval",
        "selection",
        "validation",
        "reponse",
    }
