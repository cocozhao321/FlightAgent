"""
Ingest KB markdown files into ChromaDB with multilingual embeddings.

Usage:
    python ingest.py
"""

import re
import hashlib
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from config import KB_DIR, CHROMA_DIR, EMBED_MODEL, TOP_K

# ---------------------------------------------------------------------------
# Embedding helper
# ---------------------------------------------------------------------------

_model: SentenceTransformer | None = None


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        print(f"Loading embedding model: {EMBED_MODEL}")
        _model = SentenceTransformer(EMBED_MODEL)
    return _model


def embed_passages(texts: list[str]) -> list[list[float]]:
    """Embed document passages (adds 'passage: ' prefix for e5 models)."""
    prefixed = [f"passage: {t}" for t in texts]
    return get_model().encode(prefixed, normalize_embeddings=True).tolist()


def embed_query(text: str) -> list[float]:
    """Embed a user query (adds 'query: ' prefix for e5 models)."""
    return get_model().encode(f"query: {text}", normalize_embeddings=True).tolist()


# ---------------------------------------------------------------------------
# Markdown chunking
# ---------------------------------------------------------------------------

def chunk_markdown(text: str, source: str) -> list[dict]:
    """
    Split a markdown document into chunks at level-2/3 headers.
    Long sections are further split at blank lines.
    Returns list of dicts with keys: text, source, chunk_id.
    """
    MAX_CHARS = 1200

    # Split at ## or ### headers, keeping the header with its content
    parts = re.split(r"(?=^#{2,3} )", text, flags=re.MULTILINE)

    chunks = []
    for part in parts:
        part = part.strip()
        if not part:
            continue

        if len(part) <= MAX_CHARS:
            chunks.append(part)
        else:
            # Further split at paragraph boundaries
            paragraphs = re.split(r"\n{2,}", part)
            current = ""
            for para in paragraphs:
                if current and len(current) + len(para) + 2 > MAX_CHARS:
                    chunks.append(current.strip())
                    current = para
                else:
                    current = current + "\n\n" + para if current else para
            if current.strip():
                chunks.append(current.strip())

    result = []
    for i, text_chunk in enumerate(chunks):
        chunk_id = hashlib.md5(f"{source}::{i}::{text_chunk[:80]}".encode()).hexdigest()
        result.append({"text": text_chunk, "source": source, "chunk_id": chunk_id})

    return result


# ---------------------------------------------------------------------------
# ChromaDB helpers
# ---------------------------------------------------------------------------

def get_collection() -> chromadb.Collection:
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return client.get_or_create_collection("flight_kb")


def ingest_all() -> int:
    """Ingest all markdown files from KB_DIR into ChromaDB. Returns chunk count."""
    md_files = list(KB_DIR.glob("*.md"))
    if not md_files:
        print(f"No .md files found in {KB_DIR}")
        return 0

    all_chunks: list[dict] = []
    for path in md_files:
        print(f"  Chunking: {path.name}")
        text = path.read_text(encoding="utf-8")
        chunks = chunk_markdown(text, source=path.name)
        all_chunks.extend(chunks)

    print(f"  Total chunks: {len(all_chunks)}")
    print("  Generating embeddings...")

    texts = [c["text"] for c in all_chunks]
    embeddings = embed_passages(texts)

    collection = get_collection()

    # Upsert so re-running is idempotent
    collection.upsert(
        ids=[c["chunk_id"] for c in all_chunks],
        embeddings=embeddings,
        documents=texts,
        metadatas=[{"source": c["source"]} for c in all_chunks],
    )

    print(f"  Stored {len(all_chunks)} chunks in ChromaDB at {CHROMA_DIR}")
    return len(all_chunks)


# ---------------------------------------------------------------------------
# Query helper (used by agent.py)
# ---------------------------------------------------------------------------

def search_kb(query: str, top_k: int = TOP_K) -> list[dict]:
    """
    Retrieve the top_k most relevant KB chunks for a query.
    Returns list of dicts with keys: text, source, score.
    """
    collection = get_collection()
    if collection.count() == 0:
        return [{"text": "Knowledge base is empty. Run ingest.py first.", "source": "", "score": 0.0}]

    query_vec = embed_query(query)
    results = collection.query(
        query_embeddings=[query_vec],
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas", "distances"],
    )

    chunks = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        chunks.append({
            "text": doc,
            "source": meta.get("source", ""),
            "score": round(1 - dist, 4),  # cosine similarity
        })

    return chunks


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("Ingesting knowledge base...")
    count = ingest_all()
    print(f"Done. {count} chunks ready for search.")
