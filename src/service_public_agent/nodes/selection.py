"""Nœud de sélection : extraction d'une citation exacte de la fiche la mieux classée."""

from langchain_core.runnables import Runnable
from pydantic import BaseModel

from service_public_agent.config import settings
from service_public_agent.llm import get_llm
from service_public_agent.state import AgentState, FicheCandidate

PROMPT = """Tu aides un assistant administratif français.

Tu reçois une question et une fiche officielle de service-public.fr.

Règles :
- Recopie mot pour mot, depuis le texte de la fiche, le passage qui répond à la question.
- Le passage est continu : une ou plusieurs phrases qui se suivent, sans en sauter aucune.
- Ne reformule pas, ne résume pas, n'ajoute rien : la citation doit exister telle quelle dans la fiche.

Réponds uniquement avec la citation."""


class SelectionFiche(BaseModel):
    """Réponse attendue du modèle."""

    citation: str


def formater_fiche(fiche: FicheCandidate) -> str:
    return (
        f"Titre de la fiche : {fiche['titre']}\n\nTexte de la fiche :\n{fiche['texte']}"
    )


def construire_messages(state: AgentState) -> list[tuple[str, str]]:
    contenu = (
        f"Question : {state['question_recherche']}\n\n"
        f"{formater_fiche(state['candidats'][0])}"
    )
    erreur = state.get("erreur_validation")
    if erreur:
        contenu += f"\n\nTa réponse précédente a été refusée : {erreur} Corrige-la."
    return [("system", PROMPT), ("human", contenu)]


def creer_selectionneur() -> Runnable:
    return get_llm(settings.selection_model).with_structured_output(SelectionFiche)


def selection_node(state: AgentState, selectionneur: Runnable) -> dict:
    resultat = selectionneur.invoke(construire_messages(state))
    return {
        "fiche_choisie_id": state["candidats"][0]["id"],
        "citation": resultat.citation,
    }
