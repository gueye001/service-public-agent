import pytest

from service_public_agent.nodes.analyse import AnalyseQuestion


class AnalyseurParMotsCles:
    def invoke(self, messages):
        question = messages[-1][1]
        if "meteo" in question:
            return AnalyseQuestion(intention="hors_sujet", theme="autre")
        if "papiers" in question:
            return AnalyseQuestion(intention="vague", theme="papiers")
        return AnalyseQuestion(intention="demarche", theme="papiers")


@pytest.fixture
def analyseur():
    return AnalyseurParMotsCles()
