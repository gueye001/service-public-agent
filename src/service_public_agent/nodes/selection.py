"""Nœud de sélection : choix d'une fiche et d'une citation exacte parmi les candidates."""

from langchain_core.runnables import Runnable
from pydantic import BaseModel

from service_public_agent.config import settings
from service_public_agent.llm import get_llm
from service_public_agent.state import AgentState, FicheCandidate

PROMPT = """Tu aides un assistant administratif français.

Tu reçois une question et des fiches officielles de service-public.fr, chacune précédée de son
identifiant entre crochets.

Règles :
- Choisis la fiche qui répond le mieux à la question, par son identifiant (par exemple F21091).
- Recopie mot pour mot, depuis le texte de cette fiche, la phrase qui répond à la question.
- Ne reformule pas, ne résume pas, n'ajoute rien : la citation doit exister telle quelle dans la fiche.

Réponds uniquement avec l'identifiant de la fiche et la citation."""


class SelectionFiche(BaseModel):
    """Réponse attendue du modèle."""

    fiche_id: str
    citation: str


def formater_fiches(candidats: list[FicheCandidate]) -> str:
    return "\n\n".join(
        f"[{fiche['id']}] {fiche['titre']}\n{fiche['texte']}" for fiche in candidats
    )


def construire_messages(state: AgentState) -> list[tuple[str, str]]:
    contenu = (
        f"Question : {state['question_recherche']}\n\n"
        f"Fiches :\n\n{formater_fiches(state['candidats'])}"
    )
    erreur = state.get("erreur_validation")
    if erreur:
        contenu += f"\n\nTa réponse précédente a été refusée : {erreur} Corrige-la."
    return [("system", PROMPT), ("human", contenu)]


def creer_selectionneur() -> Runnable:
    return get_llm(settings.selection_model).with_structured_output(SelectionFiche)


def selection_node(state: AgentState, selectionneur: Runnable) -> dict:
    resultat = selectionneur.invoke(construire_messages(state))
    return {"fiche_choisie_id": resultat.fiche_id, "citation": resultat.citation}
