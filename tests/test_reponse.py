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


def etat_repondu(candidats, fiche_choisie_id, citation):
    return {
        "intention": "demarche",
        "candidats": candidats,
        "fiche_choisie_id": fiche_choisie_id,
        "citation": citation,
    }


def test_reponse_cite_la_fiche_choisie():
    resultat = reponse_node(etat_repondu(CANDIDATS, "F2", "Texte deux."))

    assert resultat["statut"] == "repondu"
    assert "« Titre deux »" in resultat["reponse"]
    assert "« Texte deux. »" in resultat["reponse"]
    assert "https://exemple.fr/F2" in resultat["reponse"]


def test_reponse_propose_les_autres_fiches():
    reponse = reponse_node(etat_repondu(CANDIDATS, "F2", "Texte deux."))["reponse"]

    assert "Votre situation est différente ?" in reponse
    assert "Titre un" in reponse
    assert "https://exemple.fr/F1" in reponse
    assert reponse.count("https://exemple.fr/F2") == 1


def test_sans_autre_fiche_pas_de_liste():
    reponse = reponse_node(etat_repondu(CANDIDATS[:1], "F1", "Texte un."))["reponse"]

    assert "Votre situation est différente ?" not in reponse


def test_hors_sujet_donne_un_refus_poli():
    resultat = reponse_node({"intention": "hors_sujet"})

    assert resultat["statut"] == "hors_sujet"
    assert "ne concerne pas une démarche administrative" in resultat["reponse"]
