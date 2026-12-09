from service_public_agent.ingestion import (
    convertir_themes,
    est_pour_particuliers,
    preparer_ligne,
)


def test_theme_repete_compte_une_fois():
    texte = "Argent - Impôts - Consommation, Argent - Impôts - Consommation"
    assert convertir_themes(texte) == ["argent_impots"]


def test_theme_entreprise_ignore():
    assert convertir_themes("Travail - Formation, Ressources humaines") == ["travail"]


def test_theme_contenant_une_virgule():
    assert convertir_themes("Associations, fondations et fonds de dotation") == [
        "associations"
    ]


def test_plusieurs_themes_connus():
    assert convertir_themes("Logement, Justice") == ["logement", "justice"]


def test_aucun_theme_connu_donne_autre():
    assert convertir_themes("Étapes de vie") == ["autre"]


def test_theme_absent_donne_autre():
    assert convertir_themes(None) == ["autre"]


def test_audience_particuliers_gardee():
    assert est_pour_particuliers("Particuliers") is True


def test_audience_mixte_gardee():
    assert est_pour_particuliers("Particuliers, Professionnels") is True


def test_audience_professionnels_exclue():
    assert est_pour_particuliers("Professionnels") is False


def test_audience_absente_exclue():
    assert est_pour_particuliers(None) is False


LIGNE = {
    "chunk_id": "F1_1",
    "doc_id": "F1",
    "title": "Titre de la fiche",
    "url": "https://www.service-public.gouv.fr/particuliers/vosdroits/F1",
    "theme": "Logement, Justice",
    "text": "Texte officiel de la fiche.",
    "embeddings_bge-m3": "[0.1, 0.2, 0.3]",
}


def test_identifiant_du_morceau():
    assert preparer_ligne(LIGNE)["id"] == "F1_1"


def test_document_est_le_texte_officiel():
    assert preparer_ligne(LIGNE)["document"] == "Texte officiel de la fiche."


def test_embedding_converti_en_liste_de_nombres():
    assert preparer_ligne(LIGNE)["embedding"] == [0.1, 0.2, 0.3]


def test_metadonnees_de_la_fiche():
    metadata = preparer_ligne(LIGNE)["metadata"]
    assert metadata["doc_id"] == "F1"
    assert metadata["titre"] == "Titre de la fiche"
    assert metadata["url"] == LIGNE["url"]


def test_un_booleen_par_theme():
    metadata = preparer_ligne(LIGNE)["metadata"]
    assert metadata["theme_logement"] is True
    assert metadata["theme_justice"] is True
    assert "theme_travail" not in metadata
