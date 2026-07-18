"""Embeddings generation and caching module.

This module loads all document chunks and generates embeddings for each chunk.
Embeddings are cached in a JSON file to avoid regeneration on subsequent runs.
"""

import json
from pathlib import Path
from typing import List, Dict

from document_chunker import chunk_documents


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
    
    # Check if embeddings file already exists
    if EMBEDDINGS_FILE.exists():
        print(f"Loading cached embeddings from {EMBEDDINGS_FILE}...")
        with open(EMBEDDINGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    
    print("Generating embeddings for all chunks...")
    
    # Load chunks from previous exercise
    chunks = chunk_documents()
    
    if not chunks:
        print("No chunks found. Please run the document chunking exercise first.")
        return []
    
    # Initialize embeddings client
    embeddings_client = EmbeddingsClient()
    
    # Generate embeddings for each chunk
    embeddings_data = []
    failed_chunks = []
    for i, chunk in enumerate(chunks):
        print(f"Generating embedding {i + 1}/{len(chunks)} for chunk: {chunk['document_id']}[{chunk['chunk_index']}]")
        
        try:
            embedding = embeddings_client.get_embedding(chunk["content"])
            embeddings_data.append({
                "document_id": chunk["document_id"],
                "chunk_index": chunk["chunk_index"],
                "content": chunk["content"],
                "embedding": embedding
            })
        except Exception as e:
            print(f"Warning: Error generating embedding for chunk {i}: {e}")
            failed_chunks.append(i)
            # Continue with next chunk instead of raising
            continue
    
    if failed_chunks:
        print(f"\nWarning: Failed to generate embeddings for {len(failed_chunks)} chunks: {failed_chunks}")
    
    if not embeddings_data:
        print("ERROR: No embeddings were generated successfully.")
        raise RuntimeError("Failed to generate any embeddings. Please check API configuration.")
    
    # Save embeddings to file
    print(f"Saving embeddings to {EMBEDDINGS_FILE}...")
    with open(EMBEDDINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(embeddings_data, f, indent=2)
    
    print(f"Successfully saved {len(embeddings_data)} embeddings.")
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
