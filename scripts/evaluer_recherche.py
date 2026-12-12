"""Évalue seulement la recherche sur le banc d'essai issu de la v1 (300 questions)."""

import json
import time
from pathlib import Path

from service_public_agent.nodes.retrieval import (
    MORCEAUX_PAR_FICHE,
    creer_vector_store,
    regrouper_par_fiche,
)

FICHIER_QUESTIONS = Path("evaluation/questions_v1.json")
NB_FICHES = 8
LIMITES = (1, 3, 5, 8)


def main() -> None:
    questions = json.loads(FICHIER_QUESTIONS.read_text(encoding="utf-8"))
    vector_store = creer_vector_store()
    rangs = []
    debut = time.perf_counter()

    for question in questions:
        resultats = vector_store.similarity_search_with_score(
            question["question"], k=NB_FICHES * MORCEAUX_PAR_FICHE
        )
        classement = [
            fiche["id"] for fiche in regrouper_par_fiche(resultats, NB_FICHES)
        ]
        rangs.append(
            classement.index(question["fiche"]) + 1
            if question["fiche"] in classement
            else None
        )

    duree = time.perf_counter() - debut
    for limite in LIMITES:
        total = sum(rang is not None and rang <= limite for rang in rangs)
        print(f"Bonne fiche dans les {limite} premières : {total}/{len(rangs)}")
    print(f"Temps moyen : {duree / len(rangs):.2f} s par question")


if __name__ == "__main__":
    main()
