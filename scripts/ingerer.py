"""Remplit la base Chroma avec les fiches du dataset service-public."""

import chromadb
from datasets import load_dataset

from service_public_agent.config import settings
from service_public_agent.ingestion import NOM_COLLECTION, remplir_collection

DATASET = "AgentPublic/service-public"
COLONNES = [
    "chunk_id",
    "doc_id",
    "audience",
    "title",
    "url",
    "theme",
    "text",
    "embeddings_bge-m3",
]


def main() -> None:
    lignes = load_dataset(DATASET, split="train", streaming=True, columns=COLONNES)
    client = chromadb.PersistentClient(path=settings.chroma_dir)
    collection = client.get_or_create_collection(
        NOM_COLLECTION, configuration={"hnsw": {"space": "cosine"}}
    )
    total = remplir_collection(collection, lignes)
    print(f"{total} morceaux ingérés dans {settings.chroma_dir}.")


if __name__ == "__main__":
    main()
