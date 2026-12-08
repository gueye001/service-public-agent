"""Fabrique des modèles de langage : Ollama en développement, Groq en production."""

from langchain_core.language_models import BaseChatModel
from langchain_groq import ChatGroq
from langchain_ollama import ChatOllama

from service_public_agent.config import settings

MAX_TOKENS = 1024


def get_llm(model: str) -> BaseChatModel:
    if settings.env == "prod":
        return ChatGroq(
            model=settings.groq_model,
            api_key=settings.groq_api_key,
            temperature=0,
            max_tokens=MAX_TOKENS,
        )
    return ChatOllama(
        model=model,
        base_url=settings.ollama_base_url,
        temperature=0,
        num_predict=MAX_TOKENS,
        reasoning=False,
    )
