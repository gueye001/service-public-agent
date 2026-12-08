from service_public_agent.ingestion import convertir_themes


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
