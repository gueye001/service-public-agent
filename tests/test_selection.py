from service_public_agent.nodes.selection import PROMPT, construire_messages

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


def test_le_premier_message_contient_les_regles():
    messages = construire_messages(
        {"question_recherche": "passeport", "candidats": CANDIDATS}
    )
    assert messages[0] == ("system", PROMPT)


def test_le_second_message_contient_la_question_et_les_fiches():
    messages = construire_messages(
        {"question_recherche": "passeport", "candidats": CANDIDATS}
    )
    role, contenu = messages[1]
    assert role == "human"
    assert "passeport" in contenu
    assert "[F1] Titre un" in contenu
    assert "Texte deux." in contenu


def test_sans_erreur_pas_de_correction_demandee():
    messages = construire_messages(
        {"question_recherche": "passeport", "candidats": CANDIDATS}
    )
    assert "refusée" not in messages[1][1]


def test_apres_un_refus_l_erreur_est_transmise():
    etat = {
        "question_recherche": "passeport",
        "candidats": CANDIDATS,
        "erreur_validation": "La fiche F9 ne fait pas partie des candidates.",
    }
    contenu = construire_messages(etat)[1][1]
    assert "refusée" in contenu
    assert "La fiche F9 ne fait pas partie des candidates." in contenu
