"""État partagé entre les nœuds du graphe."""

import operator
from typing import Annotated, Literal, TypedDict

Intention = Literal["demarche", "hors_sujet", "vague"]
Statut = Literal["repondu", "hors_sujet", "escalade"]
Theme = Literal[
    "papiers",
    "famille",
    "social_sante",
    "travail",
    "logement",
    "transports",
    "argent_impots",
    "justice",
    "etranger",
    "loisirs",
    "associations",
    "autre",
]


class FicheCandidate(TypedDict):
    """Fiche service-public.fr renvoyée par la recherche."""

    id: str
    titre: str
    texte: str
    url: str
    score: float


class AgentState(TypedDict, total=False):
    """Dossier transmis de nœud en nœud."""

    question: str
    question_recherche: str
    intention: Intention
    theme: Theme | None

    question_clarification: str | None
    precision_utilisateur: str | None

    candidats: list[FicheCandidate]

    fiche_choisie_id: str | None
    citation: str | None

    est_valide: bool
    erreur_validation: str | None
    nb_tentatives: int

    statut: Statut
    reponse: str

    timings: Annotated[dict[str, float], operator.or_]
