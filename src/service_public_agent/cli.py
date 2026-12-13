"""Interface en ligne de commande : poser une question à l'agent."""

from collections.abc import Callable
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from service_public_agent.graph import build_graph


def repondre(graph, question: str, demander: Callable[[str], str]) -> str:
    config = {"configurable": {"thread_id": str(uuid4())}}
    resultat = graph.invoke({"question": question}, config)
    while "__interrupt__" in resultat:
        precision = demander(resultat["__interrupt__"][0].value)
        resultat = graph.invoke(Command(resume=precision), config)
    return resultat["reponse"]


def main() -> None:
    graph = build_graph(checkpointer=InMemorySaver())
    print(
        "Posez une question sur une démarche administrative (ligne vide pour quitter)."
    )
    while question := input("\nQuestion : ").strip():
        print()
        print(repondre(graph, question, lambda texte: input(f"{texte}\n> ")))


if __name__ == "__main__":
    main()
