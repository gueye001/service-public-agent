"""Évalue le graphe sur le jeu de questions de référence."""

import json
import sys
import time
from pathlib import Path

import chromadb
from langgraph.checkpoint.memory import InMemorySaver

from service_public_agent.config import settings
from service_public_agent.graph import build_graph
from service_public_agent.ingestion import NOM_COLLECTION

FICHIER_QUESTIONS = Path("evaluation/questions.json")


def fiches_absentes(questions: list[dict]) -> list[str]:
    client = chromadb.PersistentClient(path=settings.chroma_dir)
    collection = client.get_collection(NOM_COLLECTION)
    return [
        fiche
        for question in questions
        for fiche in question["fiches"]
        if not collection.get(where={"doc_id": fiche}, limit=1)["ids"]
    ]


def main() -> None:
    questions = json.loads(FICHIER_QUESTIONS.read_text(encoding="utf-8"))
    absentes = fiches_absentes(questions)
    if absentes:
        sys.exit(f"Fiches attendues absentes de la base : {absentes}")

    graph = build_graph(checkpointer=InMemorySaver())
    demarches = [
        question for question in questions if question["intention"] == "demarche"
    ]
    scores = {
        "intention": 0,
        "recherche": 0,
        "en_tete": 0,
        "selection": 0,
        "escalade": 0,
    }
    durees = []

    for numero, question in enumerate(questions, start=1):
        config = {"configurable": {"thread_id": f"evaluation-{numero}"}}
        debut = time.perf_counter()
        resultat = graph.invoke({"question": question["question"]}, config)
        durees.append(time.perf_counter() - debut)

        candidats = [candidat["id"] for candidat in resultat.get("candidats", [])]
        statut = resultat.get("statut", "pause")
        choisie = resultat.get("fiche_choisie_id")
        intention_ok = resultat["intention"] == question["intention"]
        recherche_ok = any(fiche in candidats for fiche in question["fiches"])
        en_tete_ok = bool(candidats) and candidats[0] in question["fiches"]
        selection_ok = statut == "repondu" and choisie in question["fiches"]

        scores["intention"] += intention_ok
        if question["intention"] == "demarche":
            scores["recherche"] += recherche_ok
            scores["en_tete"] += en_tete_ok
            scores["selection"] += selection_ok
            scores["escalade"] += statut == "escalade"

        print(
            f"{numero:2}. intention {'ok' if intention_ok else '--'}"
            f"  recherche {'ok' if recherche_ok else '--'}"
            f"  en tête {'ok' if en_tete_ok else '--'}"
            f"  sélection {'ok' if selection_ok else '--'}"
            f"  {statut:9} {choisie or '':8} {durees[-1]:5.1f} s  {question['question']}"
        )

    print(f"\nIntention : {scores['intention']}/{len(questions)}")
    print(
        f"Recherche (bonne fiche parmi les candidats) : {scores['recherche']}/{len(demarches)}"
    )
    print(f"Recherche (bonne fiche en tête) : {scores['en_tete']}/{len(demarches)}")
    print(
        f"Sélection (bonne fiche choisie et citation acceptée) : {scores['selection']}/{len(demarches)}"
    )
    print(f"Escalades : {scores['escalade']}/{len(demarches)}")
    print(f"Temps moyen : {sum(durees) / len(durees):.1f} s par question")


if __name__ == "__main__":
    main()
