"""Construction du graphe de l'agent."""

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from service_public_agent.config import settings
from service_public_agent.state import AgentState


def analyse_node(state: AgentState) -> dict:
    question = state["question"]
    if "meteo" in question:
        intention = "hors_sujet"
    elif "papiers" in question:
        intention = "vague"
    else:
        intention = "demarche"
    return {
        "intention": intention,
        "theme": "papiers",
        "question_recherche": question,
    }


def clarify_node(state: AgentState) -> dict:
    question_clarification = "Pouvez-vous préciser votre démarche ?"
    precision = interrupt(question_clarification)
    return {
        "question_clarification": question_clarification,
        "precision_utilisateur": precision,
        "question_recherche": f"{state['question']} {precision}",
    }


def retrieval_node(state: AgentState) -> dict:
    return {
        "candidats": [
            {
                "id": "fiche_1",
                "titre": "Titre de la fiche 1",
                "texte": "Texte de la fiche 1",
                "url": "https://www.service-public.fr/fiche_1",
                "score": 0.9,
            },
            {
                "id": "fiche_2",
                "titre": "Titre de la fiche 2",
                "texte": "Texte de la fiche 2",
                "url": "https://www.service-public.fr/fiche_2",
                "score": 0.8,
            },
        ]
    }


def selection_node(state: AgentState) -> dict:
    question = state["question_recherche"]
    deuxieme_essai = state.get("erreur_validation") is not None

    if "impossible" in question or ("erreur" in question and not deuxieme_essai):
        return {"fiche_choisie_id": "fiche_inconnue", "citation": ""}

    fiche = state["candidats"][0]
    return {"fiche_choisie_id": fiche["id"], "citation": fiche["texte"]}


def validation_node(state: AgentState) -> dict:
    nb_tentatives = state.get("nb_tentatives", 0) + 1
    fiches = {fiche["id"]: fiche for fiche in state["candidats"]}
    fiche_id = state["fiche_choisie_id"]

    if fiche_id not in fiches:
        return {
            "est_valide": False,
            "erreur_validation": f"La fiche {fiche_id} ne fait pas partie des candidates.",
            "nb_tentatives": nb_tentatives,
        }

    if state["citation"] not in fiches[fiche_id]["texte"]:
        return {
            "est_valide": False,
            "erreur_validation": f"La citation n'existe pas mot pour mot dans la fiche {fiche_id}.",
            "nb_tentatives": nb_tentatives,
        }

    return {
        "est_valide": True,
        "erreur_validation": None,
        "nb_tentatives": nb_tentatives,
    }


def reponse_node(state: AgentState) -> dict:
    if state["intention"] == "hors_sujet":
        return {
            "statut": "hors_sujet",
            "reponse": "Cette question ne concerne pas une démarche administrative.",
        }
    return {
        "statut": "repondu",
        "reponse": f"Réponse factice pour : {state['question_recherche']}",
    }


def escalade_node(state: AgentState) -> dict:
    return {
        "statut": "escalade",
        "reponse": (
            "Je n'ai pas trouvé de fiche officielle fiable pour cette question. "
            "Consultez service-public.fr ou contactez l'administration concernée."
        ),
    }


def route_apres_analyse(state: AgentState) -> str:
    if state["intention"] == "hors_sujet":
        return "reponse"
    if state["intention"] == "vague":
        return "clarify"
    return "retrieval"


def route_apres_validation(state: AgentState) -> str:
    if state["est_valide"]:
        return "reponse"
    if state["nb_tentatives"] < settings.max_tentatives:
        return "selection"
    return "escalade"


def build_graph(checkpointer=None):
    graph = StateGraph(AgentState)

    graph.add_node("analyse", analyse_node)
    graph.add_node("clarify", clarify_node)
    graph.add_node("retrieval", retrieval_node)
    graph.add_node("selection", selection_node)
    graph.add_node("validation", validation_node)
    graph.add_node("reponse", reponse_node)
    graph.add_node("escalade", escalade_node)

    graph.add_edge(START, "analyse")
    graph.add_conditional_edges("analyse", route_apres_analyse)
    graph.add_edge("clarify", "retrieval")
    graph.add_edge("retrieval", "selection")
    graph.add_edge("selection", "validation")
    graph.add_conditional_edges("validation", route_apres_validation)
    graph.add_edge("reponse", END)
    graph.add_edge("escalade", END)

    return graph.compile(checkpointer=checkpointer)
