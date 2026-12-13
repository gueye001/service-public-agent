from service_public_agent.graph import escalade_node

CANDIDATS = [
    {
        "id": "F1",
        "titre": "Titre un",
        "texte": "Texte un.",
        "url": "https://exemple.fr/F1",
        "score": 0.8,
    },
    {
        "id": "F2",
        "titre": "Titre deux",
        "texte": "Texte deux.",
        "url": "https://exemple.fr/F2",
        "score": 0.7,
    },
]


def test_escalade_propose_la_fiche_trouvee():
    resultat = escalade_node({"candidats": CANDIDATS})

    assert resultat["statut"] == "escalade"
    assert "Titre un : https://exemple.fr/F1" in resultat["reponse"]


def test_escalade_propose_aussi_les_autres_fiches():
    resultat = escalade_node({"candidats": CANDIDATS})

    assert "- Titre deux : https://exemple.fr/F2" in resultat["reponse"]


def test_escalade_sans_fiche_renvoie_vers_service_public():
    resultat = escalade_node({"candidats": []})

    assert resultat["statut"] == "escalade"
    assert "Je n'ai pas trouvé de fiche" in resultat["reponse"]
