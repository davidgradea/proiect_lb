"""Embeddings generation and caching module.

This module loads all document chunks and generates embeddings for each chunk.
Embeddings are cached in a JSON file to avoid regeneration on subsequent runs.
"""

import json
import logging
from pathlib import Path
from typing import List, Dict

from document_chunker import chunk_documents

logger = logging.getLogger(__name__)

EMBEDDINGS_FILE = Path(__file__).parent / "embeddings.json"


def generate_and_save_embeddings() -> List[Dict]:
    """
    Generate embeddings for all chunks and save to JSON file.
    
    If embeddings.json already exists, loads and returns cached embeddings
    without regenerating them.
    
    Returns:
        List of dicts with structure:
        {
            "document_id": str,
            "chunk_index": int,
            "content": str,
            "embedding": list[float]
        }
    """
    from embeddings_client import EmbeddingsClient
    
    if EMBEDDINGS_FILE.exists():
        logger.info("Loading cached embeddings from %s...", EMBEDDINGS_FILE)
        with open(EMBEDDINGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)

    logger.info("Generating embeddings for all chunks...")

    chunks = chunk_documents()

    if not chunks:
        logger.warning("No chunks found. Please run the document chunking exercise first.")
        return []

    embeddings_client = EmbeddingsClient()

    embeddings_data = []
    failed_chunks = []
    for i, chunk in enumerate(chunks):
        logger.debug(
            "Generating embedding %d/%d for chunk: %s[%d]",
            i + 1, len(chunks), chunk["document_id"], chunk["chunk_index"]
        )

        try:
            embedding = embeddings_client.get_embedding(chunk["content"])
            embeddings_data.append({
                "document_id": chunk["document_id"],
                "chunk_index": chunk["chunk_index"],
                "content": chunk["content"],
                "embedding": embedding
            })
        except Exception:
            logger.warning("Error generating embedding for chunk %d", i, exc_info=True)
            failed_chunks.append(i)
            continue

    if failed_chunks:
        logger.warning("Failed to generate embeddings for %d chunks: %s", len(failed_chunks), failed_chunks)

    if not embeddings_data:
        logger.error("No embeddings were generated successfully.")
        raise RuntimeError("Failed to generate any embeddings. Please check API configuration.")

    logger.info("Saving embeddings to %s...", EMBEDDINGS_FILE)
    with open(EMBEDDINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(embeddings_data, f, indent=2)

    logger.info("Successfully saved %d embeddings.", len(embeddings_data))
    return embeddings_data


def load_embeddings() -> List[Dict]:
    """
    Load embeddings from cached file.
    
    Returns:
        List of embedding dicts, or empty list if file doesn't exist.
    """
    if not EMBEDDINGS_FILE.exists():
        return []
    
    with open(EMBEDDINGS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)
