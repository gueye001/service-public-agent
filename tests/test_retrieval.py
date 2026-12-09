from service_public_agent.nodes.retrieval import construire_filtre


def test_theme_connu_donne_un_filtre():
    assert construire_filtre("logement") == {"theme_logement": True}


def test_theme_autre_ne_filtre_pas():
    assert construire_filtre("autre") is None


def test_theme_absent_ne_filtre_pas():
    assert construire_filtre(None) is None
