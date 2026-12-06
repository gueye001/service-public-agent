from service_public_agent.graph import validation_node

CANDIDATS = [
    {
        "id": "fiche_1",
        "titre": "Carte d'identité : perte",
        "texte": "En cas de perte, faites une déclaration en mairie.",
        "url": "https://www.service-public.fr/fiche_1",
        "score": 0.9,
    },
]


def test_fiche_hors_des_candidates_refusee():
    state = {"candidats": CANDIDATS, "fiche_choisie_id": "fiche_9", "citation": "perte"}

    resultat = validation_node(state)

    assert resultat["est_valide"] is False
    assert "fiche_9" in resultat["erreur_validation"]


def test_citation_absente_refusee():
    state = {
        "candidats": CANDIDATS,
        "fiche_choisie_id": "fiche_1",
        "citation": "rendez-vous en préfecture",
    }

    resultat = validation_node(state)

    assert resultat["est_valide"] is False
    assert "citation" in resultat["erreur_validation"]


def test_choix_correct_accepte():
    state = {
        "candidats": CANDIDATS,
        "fiche_choisie_id": "fiche_1",
        "citation": "faites une déclaration en mairie",
    }

    resultat = validation_node(state)

    assert resultat["est_valide"] is True
    assert resultat["erreur_validation"] is None


def test_nb_tentatives_augmente():
    state = {
        "candidats": CANDIDATS,
        "fiche_choisie_id": "fiche_1",
        "citation": "faites une déclaration en mairie",
        "nb_tentatives": 1,
    }

    resultat = validation_node(state)

    assert resultat["nb_tentatives"] == 2
