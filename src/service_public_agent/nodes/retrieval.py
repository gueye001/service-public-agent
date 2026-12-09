"""Nœud de recherche : fiches candidates depuis la base vectorielle."""

from service_public_agent.state import Theme


def construire_filtre(theme: Theme | None) -> dict | None:
    if theme is None or theme == "autre":
        return None
    return {f"theme_{theme}": True}
