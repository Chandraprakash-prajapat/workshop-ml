"""Build the clinic knowledge-base index (TF-IDF + FAISS) from rag/knowledge_base/*.md.

Run once, and again whenever you edit the .md files:
    python -m rag.build_index
"""
import sys

from rag.document_loader import build_chunks
from rag.rag_config_loader import load_rag_config
from rag.vector_store import VectorStore
from src.exception import CustomException
from src.logger import get_logger

logger = get_logger(__name__)


def main():
    try:
        config = load_rag_config()
        kb = config["knowledge_base"]
        chunks = build_chunks(kb["source_dir"], kb["chunk_size"], kb["chunk_overlap"])
        if not chunks:
            raise RuntimeError(f"No .md files found in {kb['source_dir']}")
        VectorStore(config).build(chunks)
        print(f"Index built: {len(chunks)} chunks from {kb['source_dir']}")
    except Exception as e:
        raise CustomException(e, sys)


if __name__ == "__main__":
    main()
