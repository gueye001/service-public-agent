import uuid

import chromadb
import pytest

from service_public_agent.ingestion import remplir_collection


@pytest.fixture
def collection():
    client = chromadb.EphemeralClient()
    nom = f"test_{uuid.uuid4().hex}"
    yield client.create_collection(nom)
    client.delete_collection(nom)


def creer_ligne(chunk_id, audience="Particuliers"):
    return {
        "chunk_id": chunk_id,
        "doc_id": chunk_id.split("_")[0],
        "audience": audience,
        "title": "Titre",
        "url": "https://www.service-public.gouv.fr/particuliers/vosdroits/F1",
        "theme": "Logement",
        "text": f"Texte de {chunk_id}.",
        "embeddings_bge-m3": "[0.1, 0.2, 0.3]",
    }


LIGNES = [
    creer_ligne("F1_1"),
    creer_ligne("F1_2"),
    creer_ligne("F2_1", audience="Professionnels"),
]


def test_seules_les_fiches_particuliers_sont_stockees(collection):
    remplir_collection(collection, LIGNES)
    assert collection.count() == 2


def test_renvoie_le_nombre_de_lignes_stockees(collection):
    assert remplir_collection(collection, LIGNES) == 2


def test_fonctionne_avec_des_lots_plus_petits(collection):
    remplir_collection(collection, LIGNES, taille_lot=1)
    assert collection.count() == 2


def test_relancer_ne_cree_pas_de_doublons(collection):
    remplir_collection(collection, LIGNES)
    remplir_collection(collection, LIGNES)
    assert collection.count() == 2


def test_filtre_par_theme(collection):
    remplir_collection(collection, LIGNES)
    resultat = collection.get(where={"theme_logement": True})
    assert sorted(resultat["ids"]) == ["F1_1", "F1_2"]
