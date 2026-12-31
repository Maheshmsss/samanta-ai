"""
Lightweight RAG (Retrieval-Augmented Generation) service.

The knowledge base is the original 12-entry Samanta guidance set, now versioned
and tagged as `samanta_guidance` rather than an official legal or WCAG
standard. Retrieval is intentionally category-based and explainable.

RAG flow:
    user document -> barrier categories identified (deterministic + optional LLM)
        -> retrieve_guidelines_for_category(category)
        -> guideline text + keys included in the LLM prompt as TRUSTED guidance
        -> provider returns guideline keys which are validated against retrieved
           rows before being attached to a finding
        -> deterministic provider attaches only mapped, validated keys

Advanced retrieval (BM25/vector/hybrid) is intentionally not added unless the
evaluation suite demonstrates a meaningful improvement over this baseline.
"""
import json
import logging
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from app.config import get_settings
from app.models.analysis import Guideline

logger = logging.getLogger("samanta.rag")


def _guidelines_path() -> Path:
    return Path(get_settings().GUIDELINES_PATH)


def load_guidelines_from_disk() -> List[dict]:
    """Load the versioned local guideline knowledge base from JSON."""
    path = _guidelines_path()
    if not path.exists():
        logger.warning("Guideline knowledge base not found at %s", path)
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def seed_guidelines(db) -> int:
    """
    Insert missing guidelines and update existing ones in place.

    Existing rows (including rows created by v0.1 before key/version columns
    existed) are matched by key, or by category+title, and updated without
    deleting data. Returns the number of newly inserted rows.
    """
    guidelines = load_guidelines_from_disk()
    inserted = 0
    changed = False
    for g in guidelines:
        key = g.get("key")
        row = db.query(Guideline).filter(Guideline.key == key).first() if key else None
        if row is None:
            row = (
                db.query(Guideline)
                .filter(Guideline.category == g["category"], Guideline.title == g["title"])
                .first()
            )
        if row is None:
            db.add(
                Guideline(
                    key=key,
                    category=g["category"],
                    title=g["title"],
                    content=g["content"],
                    source=g.get("source"),
                    version=g.get("version", 1),
                    guidance_type=g.get("guidance_type", "samanta_guidance"),
                )
            )
            inserted += 1
            changed = True
        else:
            updates = {
                "key": key,
                "category": g["category"],
                "title": g["title"],
                "content": g["content"],
                "source": g.get("source"),
                "version": g.get("version", 1),
                "guidance_type": g.get("guidance_type", "samanta_guidance"),
            }
            for field, value in updates.items():
                if getattr(row, field) != value:
                    setattr(row, field, value)
                    changed = True
    if changed:
        db.commit()
    return inserted


def retrieve_guidelines_for_category(db, category: str, limit: int = 2) -> List[Guideline]:
    """Retrieve guidelines for a barrier category (stable key order)."""
    return (
        db.query(Guideline)
        .filter(Guideline.category == category)
        .order_by(Guideline.key.asc(), Guideline.title.asc())
        .limit(limit)
        .all()
    )


def retrieve_guidelines_for_categories(db, categories: Iterable[str]) -> List[Guideline]:
    """Retrieve unique guidelines for a list of categories."""
    seen = set()
    result: List[Guideline] = []
    for category in categories:
        for guideline in retrieve_guidelines_for_category(db, category):
            identity = guideline.key or guideline.id
            if identity in seen:
                continue
            seen.add(identity)
            result.append(guideline)
    return result


def build_guidance_context(db, categories: List[str]) -> str:
    """
    Build a short text block of retrieved guidance for a prompt. Guideline text
    is trusted reference material and is kept separate from untrusted document
    text by the prompt builder.
    """
    lines = []
    for guideline in retrieve_guidelines_for_categories(db, categories):
        key = guideline.key or guideline.id
        lines.append(
            f"- [{key}] ({guideline.category}) {guideline.title}: {guideline.content}"
        )
    return "\n".join(lines)


def validate_guideline_references(db, keys: Iterable[str]) -> List[str]:
    """Return only guideline keys that actually exist in the knowledge base."""
    requested = [str(k) for k in keys if k]
    if not requested:
        return []
    rows = db.query(Guideline).filter(Guideline.key.in_(requested)).all()
    existing = {row.key for row in rows}
    # Preserve order and remove duplicates.
    result: List[str] = []
    for key in requested:
        if key in existing and key not in result:
            result.append(key)
    return result


def get_guideline_reference_map(db, keys: Iterable[str]) -> Dict[str, Guideline]:
    requested = [str(k) for k in keys if k]
    if not requested:
        return {}
    rows = db.query(Guideline).filter(Guideline.key.in_(requested)).all()
    return {row.key: row for row in rows}


def get_guideline_by_key(db, key: str) -> Optional[Guideline]:
    return db.query(Guideline).filter(Guideline.key == key).first()


ALL_GUIDELINE_CATEGORIES = [
    "language_accessibility",
    "readability",
    "instruction_clarity",
    "visual_document_accessibility",
    "digital_accessibility",
    "information_completeness",
]
