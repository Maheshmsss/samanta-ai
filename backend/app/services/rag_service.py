"""
Lightweight RAG (Retrieval-Augmented Generation) service.

For this prototype we use SIMPLE, EXPLAINABLE keyword-based retrieval over a
small local JSON knowledge base rather than a full vector database. This is
a deliberate, documented simplification (see docs/architecture.md) - the
retrieval interface (`retrieve_guidelines_for_category`) is written so it can
be swapped for embeddings/vector search later without changing callers.

RAG flow used by this project:
    user document -> barrier category identified (deterministic + AI)
        -> retrieve_guidelines_for_category(category)
        -> guideline text is included in the LLM prompt (ai_service.py)
        -> LLM (or mock) produces a grounded recommendation
"""
import json
from pathlib import Path
from typing import List

from app.models.analysis import Guideline

GUIDELINES_PATH = Path(__file__).resolve().parents[3] / "data" / "guidelines" / "guidelines.json"


def load_guidelines_from_disk() -> List[dict]:
    """Load the local guideline knowledge base from JSON."""
    if not GUIDELINES_PATH.exists():
        return []
    with open(GUIDELINES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def seed_guidelines(db) -> int:
    """
    Load guidelines.json into the database if the guidelines table is empty.
    Returns the number of guidelines inserted.
    """
    existing_count = db.query(Guideline).count()
    if existing_count > 0:
        return 0

    guidelines = load_guidelines_from_disk()
    for g in guidelines:
        db.add(Guideline(category=g["category"], title=g["title"], content=g["content"], source=g.get("source")))
    db.commit()
    return len(guidelines)


def retrieve_guidelines_for_category(db, category: str, limit: int = 2) -> List[Guideline]:
    """
    Retrieve the most relevant guidelines for a given barrier category.
    This is the "R" (retrieval) step of the RAG pipeline.
    """
    return (
        db.query(Guideline)
        .filter(Guideline.category == category)
        .limit(limit)
        .all()
    )


def build_guidance_context(db, categories: List[str]) -> str:
    """
    Build a short text block of retrieved guidance for the given categories,
    suitable for inclusion in an LLM prompt. Used by ai_service.py.
    """
    lines = []
    seen_titles = set()
    for category in categories:
        for guideline in retrieve_guidelines_for_category(db, category):
            if guideline.title in seen_titles:
                continue
            seen_titles.add(guideline.title)
            lines.append(f"- [{category}] {guideline.title}: {guideline.content}")
    return "\n".join(lines)
