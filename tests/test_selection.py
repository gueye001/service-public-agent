from service_public_agent.nodes.selection import (
    PROMPT,
    SelectionFiche,
    construire_messages,
    selection_node,
)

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


def test_le_modele_ne_renvoie_que_la_citation():
    assert set(SelectionFiche.model_fields) == {"citation"}


def test_le_premier_message_contient_les_regles():
    messages = construire_messages(
        {"question_recherche": "passeport", "candidats": CANDIDATS}
    )
    assert messages[0] == ("system", PROMPT)


def test_le_second_message_contient_la_question_et_la_premiere_fiche():
    messages = construire_messages(
        {"question_recherche": "passeport", "candidats": CANDIDATS}
    )
    role, contenu = messages[1]
    assert role == "human"
    assert "passeport" in contenu
    assert "Titre un" in contenu
    assert "Texte un." in contenu


def test_les_autres_fiches_ne_sont_pas_envoyees():
    contenu = construire_messages(
        {"question_recherche": "passeport", "candidats": CANDIDATS}
    )[1][1]
    assert "Titre deux" not in contenu
    assert "Texte deux." not in contenu


def test_le_titre_et_le_texte_sont_separes():
    contenu = construire_messages(
        {"question_recherche": "passeport", "candidats": CANDIDATS}
    )[1][1]
    assert "Titre de la fiche : Titre un" in contenu
    assert "Texte de la fiche :\nTexte un." in contenu


def test_sans_erreur_pas_de_correction_demandee():
    messages = construire_messages(
        {"question_recherche": "passeport", "candidats": CANDIDATS}
    )
    assert "refusée" not in messages[1][1]


def test_apres_un_refus_l_erreur_est_transmise():
    etat = {
        "question_recherche": "passeport",
        "candidats": CANDIDATS,
        "erreur_validation": "La citation n'existe pas mot pour mot dans la fiche F1.",
    }
    contenu = construire_messages(etat)[1][1]
    assert "refusée" in contenu
    assert "La citation n'existe pas mot pour mot dans la fiche F1." in contenu


class FauxSelectionneur:
    def __init__(self, reponse):
        self.reponse = reponse
        self.messages_recus = None

    def invoke(self, messages):
        self.messages_recus = messages
        return self.reponse


def test_selection_retient_la_premiere_fiche_et_la_citation():
    selectionneur = FauxSelectionneur(SelectionFiche(citation="Texte un."))
    etat = {"question_recherche": "passeport", "candidats": CANDIDATS}

    resultat = selection_node(etat, selectionneur)

    assert resultat == {"fiche_choisie_id": "F1", "citation": "Texte un."}


def test_selection_envoie_les_messages_construits():
    selectionneur = FauxSelectionneur(SelectionFiche(citation="Texte un."))
    etat = {"question_recherche": "passeport", "candidats": CANDIDATS}

    selection_node(etat, selectionneur)

    assert selectionneur.messages_recus == construire_messages(etat)
