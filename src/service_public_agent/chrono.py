"""Mesure de la durée de chaque nœud du graphe."""

import time
from collections.abc import Callable

from service_public_agent.state import AgentState

Noeud = Callable[[AgentState], dict]


def chronometrer(nom: str, noeud: Noeud) -> Noeud:
    def noeud_chronometre(state: AgentState) -> dict:
        debut = time.perf_counter()
        resultat = noeud(state)
        return {**resultat, "timings": {nom: time.perf_counter() - debut}}

    return noeud_chronometre
