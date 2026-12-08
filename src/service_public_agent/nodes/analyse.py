"""Nœud d'analyse : intention et thème de la question."""

from langchain_core.runnables import Runnable
from pydantic import BaseModel

from service_public_agent.config import settings
from service_public_agent.llm import get_llm
from service_public_agent.state import AgentState, Intention, Theme

PROMPT = """Tu classes des questions posées à un assistant administratif français.

Intentions :
- demarche : question précise sur une démarche administrative.
- hors_sujet : question sans rapport avec l'administration française.
- vague : question administrative trop imprécise pour savoir de quelle démarche il s'agit.

Exemples :
- "Comment renouveler mon passeport ?" -> demarche, papiers
- "Quelle est la recette de la pizza ?" -> hors_sujet, autre
- "J'ai une question sur mes droits." -> vague, autre

Réponds uniquement avec l'intention et le thème."""


class AnalyseQuestion(BaseModel):
    """Réponse attendue du modèle."""

    intention: Intention
    theme: Theme


def creer_analyseur() -> Runnable:
    return get_llm(settings.analyse_model).with_structured_output(AnalyseQuestion)


def analyse_node(state: AgentState, analyseur: Runnable) -> dict:
    resultat = analyseur.invoke([("system", PROMPT), ("human", state["question"])])
    return {
        "intention": resultat.intention,
        "theme": resultat.theme,
        "question_recherche": state["question"],
    }
