"""Construction du graphe de l'agent."""

from functools import partial

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from service_public_agent.chrono import chronometrer
from service_public_agent.config import settings
from service_public_agent.nodes.analyse import analyse_node, creer_analyseur
from service_public_agent.nodes.retrieval import creer_vector_store, retrieval_node
from service_public_agent.nodes.selection import creer_selectionneur, selection_node
from service_public_agent.state import AgentState, FicheCandidate


def clarify_node(state: AgentState) -> dict:
    question_clarification = "Pouvez-vous préciser votre démarche ?"
    precision = interrupt(question_clarification)
    return {
        "question_clarification": question_clarification,
        "precision_utilisateur": precision,
        "question_recherche": f"{state['question']} {precision}",
    }


def normaliser_espaces(texte: str) -> str:
    return " ".join(texte.split())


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

    citation = normaliser_espaces(state["citation"])
    if citation not in normaliser_espaces(fiches[fiche_id]["texte"]):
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


def lister_fiches(fiches: list[FicheCandidate]) -> str:
    return "\n".join(f"- {fiche['titre']} : {fiche['url']}" for fiche in fiches)


def reponse_node(state: AgentState) -> dict:
    if state["intention"] == "hors_sujet":
        return {
            "statut": "hors_sujet",
            "reponse": "Cette question ne concerne pas une démarche administrative.",
        }
    fiche = next(f for f in state["candidats"] if f["id"] == state["fiche_choisie_id"])
    reponse = (
        f"D'après la fiche « {fiche['titre']} » de service-public.fr :\n\n"
        f"« {state['citation']} »\n\n"
        f"Source : {fiche['url']}"
    )
    autres = [f for f in state["candidats"] if f["id"] != fiche["id"]]
    if autres:
        reponse += (
            "\n\nVotre situation est différente ? Consultez aussi :\n"
            f"{lister_fiches(autres)}"
        )
    return {"statut": "repondu", "reponse": reponse}


def escalade_node(state: AgentState) -> dict:
    candidats = state.get("candidats") or []
    if not candidats:
        return {
            "statut": "escalade",
            "reponse": (
                "Je n'ai pas trouvé de fiche officielle fiable pour cette question. "
                "Consultez service-public.fr ou contactez l'administration concernée."
            ),
        }
    fiche, *autres = candidats
    reponse = (
        "Je n'ai pas pu extraire un passage fiable, "
        "mais cette fiche officielle devrait vous aider :\n"
        f"{fiche['titre']} : {fiche['url']}"
    )
    if autres:
        reponse += f"\n\nConsultez aussi :\n{lister_fiches(autres)}"
    return {"statut": "escalade", "reponse": reponse}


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


def build_graph(
    checkpointer=None, analyseur=None, vector_store=None, selectionneur=None
):
    if analyseur is None:
        analyseur = creer_analyseur()
    if vector_store is None:
        vector_store = creer_vector_store()
    if selectionneur is None:
        selectionneur = creer_selectionneur()

    graph = StateGraph(AgentState)

    noeuds = {
        "analyse": partial(analyse_node, analyseur=analyseur),
        "clarify": clarify_node,
        "retrieval": partial(retrieval_node, vector_store=vector_store),
        "selection": partial(selection_node, selectionneur=selectionneur),
        "validation": validation_node,
        "reponse": reponse_node,
        "escalade": escalade_node,
    }
    for nom, noeud in noeuds.items():
        graph.add_node(nom, chronometrer(nom, noeud))

    graph.add_edge(START, "analyse")
    graph.add_conditional_edges("analyse", route_apres_analyse)
    graph.add_edge("clarify", "retrieval")
    graph.add_edge("retrieval", "selection")
    graph.add_edge("selection", "validation")
    graph.add_conditional_edges("validation", route_apres_validation)
    graph.add_edge("reponse", END)
    graph.add_edge("escalade", END)

    return graph.compile(checkpointer=checkpointer)
