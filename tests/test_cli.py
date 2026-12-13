from langgraph.checkpoint.memory import InMemorySaver

from service_public_agent.cli import repondre
from service_public_agent.graph import build_graph


class FausseSaisie:
    def __init__(self, reponse):
        self.reponse = reponse
        self.questions_posees = []

    def __call__(self, question):
        self.questions_posees.append(question)
        return self.reponse


def test_question_precise_repond_sans_rien_demander(composants):
    graph = build_graph(checkpointer=InMemorySaver(), **composants)
    saisie = FausseSaisie("inutile")

    reponse = repondre(graph, "perte carte identite", saisie)

    assert "Texte de la fiche 1" in reponse
    assert saisie.questions_posees == []


def test_question_vague_demande_une_precision_puis_repond(composants):
    graph = build_graph(checkpointer=InMemorySaver(), **composants)
    saisie = FausseSaisie("carte d'identite")

    reponse = repondre(graph, "perdu mes papiers", saisie)

    assert saisie.questions_posees == ["Pouvez-vous préciser votre démarche ?"]
    assert "Texte de la fiche 1" in reponse


def test_question_hors_sujet(composants):
    graph = build_graph(checkpointer=InMemorySaver(), **composants)

    reponse = repondre(graph, "meteo", FausseSaisie("inutile"))

    assert "ne concerne pas une démarche administrative" in reponse


def test_chaque_question_a_sa_propre_conversation(composants):
    graph = build_graph(checkpointer=InMemorySaver(), **composants)
    saisie = FausseSaisie("carte d'identite")

    repondre(graph, "perdu mes papiers", saisie)
    repondre(graph, "perdu mes papiers", saisie)

    assert len(saisie.questions_posees) == 2
