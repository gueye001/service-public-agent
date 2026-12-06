import pytest
from pydantic import ValidationError

from service_public_agent.config import Settings


def test_valeurs_par_defaut():
    settings = Settings(_env_file=None)

    assert settings.env == "dev"
    assert settings.top_k == 5
    assert settings.groq_api_key.get_secret_value() == ""


def test_top_k_converti_en_entier(monkeypatch):
    monkeypatch.setenv("TOP_K", "10")

    settings = Settings(_env_file=None)

    assert settings.top_k == 10


def test_selection_model_lu_depuis_l_environnement(monkeypatch):
    monkeypatch.setenv("SELECTION_MODEL", "modele-de-test")

    settings = Settings(_env_file=None)

    assert settings.selection_model == "modele-de-test"


def test_top_k_invalide_refuse(monkeypatch):
    monkeypatch.setenv("TOP_K", "cinq")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_env_invalide_refuse(monkeypatch):
    monkeypatch.setenv("ENV", "production")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)
