"""Évalue seulement le nœud d'analyse sur le jeu de questions de référence."""

import json
from pathlib import Path

from service_public_agent.nodes.analyse import analyse_node, creer_analyseur

FICHIER_QUESTIONS = Path("evaluation/questions.json")


def main() -> None:
    questions = json.loads(FICHIER_QUESTIONS.read_text(encoding="utf-8"))
    analyseur = creer_analyseur()
    obtenues = []

    for numero, question in enumerate(questions, start=1):
        intention = analyse_node({"question": question["question"]}, analyseur)[
            "intention"
        ]
        obtenues.append(intention)
        ok = "ok" if intention == question["intention"] else "--"
        print(
            f"{numero:2}. {ok}  attendu {question['intention']:9}"
            f"  obtenu {intention:10}  {question['question']}"
        )

    paires = list(zip(questions, obtenues))
    vagues = [
        obtenue for question, obtenue in paires if question["intention"] == "vague"
    ]
    precises = [
        obtenue for question, obtenue in paires if question["intention"] == "demarche"
    ]

    print(f"\nQuestions ambiguës reconnues : {vagues.count('vague')}/{len(vagues)}")
    print(
        f"Questions précises bien classées : {precises.count('demarche')}/{len(precises)}"
    )
    print(f"  dont clarifications inutiles : {precises.count('vague')}")
    print(f"  dont classées hors sujet à tort : {precises.count('hors_sujet')}")


if __name__ == "__main__":
    main()
