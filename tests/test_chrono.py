from service_public_agent.chrono import chronometrer


def faux_noeud(state):
    return {"reponse": f"réponse à {state['question']}"}


def test_le_resultat_du_noeud_est_conserve():
    noeud = chronometrer("essai", faux_noeud)
    resultat = noeud({"question": "passeport"})
    assert resultat["reponse"] == "réponse à passeport"


def test_la_duree_est_ajoutee_sous_le_nom_du_noeud():
    noeud = chronometrer("essai", faux_noeud)
    resultat = noeud({"question": "passeport"})
    assert list(resultat["timings"]) == ["essai"]
    assert resultat["timings"]["essai"] >= 0
