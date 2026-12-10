from service_public_agent.graph import reponse_node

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


def test_reponse_cite_la_fiche_choisie():
    etat = {
        "intention": "demarche",
        "candidats": CANDIDATS,
        "fiche_choisie_id": "F2",
        "citation": "Texte deux.",
    }

    resultat = reponse_node(etat)

    assert resultat["statut"] == "repondu"
    assert "« Titre deux »" in resultat["reponse"]
    assert "« Texte deux. »" in resultat["reponse"]
    assert "https://exemple.fr/F2" in resultat["reponse"]


def test_hors_sujet_donne_un_refus_poli():
    resultat = reponse_node({"intention": "hors_sujet"})

    assert resultat["statut"] == "hors_sujet"
    assert "ne concerne pas une démarche administrative" in resultat["reponse"]
