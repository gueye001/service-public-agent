"""Construction du graphe de l'agent."""

from langgraph.graph import END, START, StateGraph

from service_public_agent.state import AgentState


def analyse_node(state: AgentState) -> dict:
    intention = "hors_sujet" if "meteo" in state["question"] else "demarche"
    return {
        "intention": intention,
        "theme": "papiers",
        "question_recherche": state["question"],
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


def route_apres_analyse(state: AgentState) -> str:
    if state["intention"] == "hors_sujet":
        return "reponse"
    return "retrieval"


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("analyse", analyse_node)
    graph.add_node("retrieval", retrieval_node)
    graph.add_node("reponse", reponse_node)

    graph.add_edge(START, "analyse")
    graph.add_conditional_edges("analyse", route_apres_analyse)
    graph.add_edge("retrieval", "reponse")
    graph.add_edge("reponse", END)

    return graph.compile()
