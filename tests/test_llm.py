from langchain_groq import ChatGroq
from langchain_ollama import ChatOllama, OllamaEmbeddings
from pydantic import SecretStr

from service_public_agent.config import settings
from service_public_agent.llm import get_embeddings, get_llm


def test_dev_utilise_ollama(monkeypatch):
    monkeypatch.setattr(settings, "env", "dev")

    llm = get_llm("qwen3:4b")

    assert isinstance(llm, ChatOllama)
    assert llm.model == "qwen3:4b"
    assert llm.reasoning is False


def test_prod_utilise_groq(monkeypatch):
    monkeypatch.setattr(settings, "env", "prod")
    monkeypatch.setattr(settings, "groq_api_key", SecretStr("cle-de-test"))

    llm = get_llm("qwen3:4b")

    assert isinstance(llm, ChatGroq)
    assert llm.model_name == settings.groq_model


def test_embeddings_utilise_ollama():
    embeddings = get_embeddings()

    assert isinstance(embeddings, OllamaEmbeddings)
    assert embeddings.model == settings.embedding_model
