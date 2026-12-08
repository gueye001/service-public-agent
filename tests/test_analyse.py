from service_public_agent.nodes.analyse import AnalyseQuestion, analyse_node


class FauxAnalyseur:
    def __init__(self, reponse):
        self.reponse = reponse
        self.messages_recus = None

    def invoke(self, messages):
        self.messages_recus = messages
        return self.reponse


def test_analyse_ecrit_intention_et_theme():
    faux = FauxAnalyseur(AnalyseQuestion(intention="demarche", theme="papiers"))

    resultat = analyse_node({"question": "perte carte identite"}, analyseur=faux)

    assert resultat["intention"] == "demarche"
    assert resultat["theme"] == "papiers"
    assert resultat["question_recherche"] == "perte carte identite"


def test_analyse_envoie_la_question_au_modele():
    faux = FauxAnalyseur(AnalyseQuestion(intention="hors_sujet", theme="autre"))

    analyse_node({"question": "meteo demain"}, analyseur=faux)

    assert faux.messages_recus[-1] == ("human", "meteo demain")
