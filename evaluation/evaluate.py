"""Offline evaluation harness for Samanta AI.

Runs the hand-labelled golden cases through the deterministic assessment and
scoring pipeline in an isolated temporary SQLite database, checks score
invariants, and compares the curated guideline retrieval baseline with a
lightweight BM25 baseline. No external AI provider or network call is made.

Usage:
    python evaluation/evaluate.py
    python evaluation/evaluate.py --output evaluation/results/latest.json --markdown evaluation/results/summary.md
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = REPO_ROOT / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

# Configure an isolated deterministic environment BEFORE importing the app.
_TMP_DB = Path(tempfile.gettempdir()) / "samanta_eval.db"
if _TMP_DB.exists():
    _TMP_DB.unlink()
os.environ.update(
    {
        "AI_PROVIDER": "deterministic",
        "DATABASE_URL": f"sqlite:///{_TMP_DB.as_posix()}",
        "GROQ_API_KEY": "",
        "LLM_API_KEY": "",
        "LANGSMITH_TRACING": "false",
        "RATE_LIMIT_ENABLED": "false",
        "GUIDELINES_PATH": str(REPO_ROOT / "data" / "guidelines" / "guidelines.json"),
    }
)

from app.ai import deterministic  # noqa: E402
from app.database import SessionLocal, engine, init_db  # noqa: E402
from app.models.analysis import Guideline  # noqa: E402
from app.services import rag_service, scoring_service  # noqa: E402


def load_cases(path: Path) -> list[dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    cases = payload["cases"]
    for case in cases:
        if "source_file" in case:
            case["resolved_text"] = (
                REPO_ROOT / case["source_file"]
            ).read_text(encoding="utf-8")
        else:
            case["resolved_text"] = case["text"]
    return cases


def evaluate_assessment(cases: list[dict], db) -> dict:
    tp = fn = fp = 0
    labeled_total = labeled_correct = 0
    labeled_pass_total = labeled_pass_correct = 0
    labeled_unavailable_total = labeled_unavailable_correct = 0
    per_case = []
    invariant_failures = []
    actual_scores = []

    for case in cases:
        case_id = case["id"]
        output, checks = deterministic.analyze_deterministically(case["resolved_text"], db)
        score_result = scoring_service.evaluate_score(output.barriers, checks)
        by_id = {check["check_id"]: check for check in checks}

        # --- structural and scoring invariants ---
        if len(checks) != deterministic.TOTAL_CHECKS:
            invariant_failures.append(f"{case_id}: expected 12 checks, got {len(checks)}")
        if len(by_id) != deterministic.TOTAL_CHECKS:
            invariant_failures.append(f"{case_id}: duplicate check ids")
        if (score_result.score is None) != (score_result.coverage_percent < 70.0):
            invariant_failures.append(f"{case_id}: score/coverage gate mismatch")
        if score_result.score is None and score_result.score_label != "Limited assessment":
            invariant_failures.append(f"{case_id}: null score must be Limited assessment")
        if score_result.score == 100 and score_result.coverage_percent < 100.0:
            invariant_failures.append(f"{case_id}: 100 issued with partial coverage")
        if score_result.score is not None and not 0 <= score_result.score <= 100:
            invariant_failures.append(f"{case_id}: score out of range")
        for barrier in output.barriers:
            reference_keys = set(barrier.guideline_references or [])
            known_keys = set(deterministic.CHECK_GUIDELINE_MAP.get(barrier.check_id, []))
            if not reference_keys:
                invariant_failures.append(f"{case_id}: barrier {barrier.check_id} has no guidance")
            elif not reference_keys <= known_keys:
                invariant_failures.append(
                    f"{case_id}: barrier {barrier.check_id} cites unexpected guideline keys"
                )

        expected_barriers = set(case.get("expected_barriers", []))
        expected_passes = set(case.get("expected_passes", []))
        expected_unavailable = set(case.get("expected_unavailable", []))

        actual_barriers = {
            check_id
            for check_id, check in by_id.items()
            if check["outcome"] == "barrier"
        }
        mismatches = []
        for check_id in sorted(expected_barriers):
            if check_id in actual_barriers:
                tp += 1
                labeled_correct += 1
            else:
                fn += 1
                mismatches.append(
                    {
                        "check_id": check_id,
                        "expected": "barrier",
                        "actual": by_id[check_id]["outcome"] if check_id in by_id else "missing",
                    }
                )
            labeled_total += 1

        for check_id in sorted(expected_passes):
            actual = by_id[check_id]["outcome"] if check_id in by_id else "missing"
            labeled_total += 1
            labeled_pass_total += 1
            if actual == "barrier":
                fp += 1
                mismatches.append(
                    {"check_id": check_id, "expected": "pass", "actual": actual}
                )
            elif actual == "pass":
                labeled_correct += 1
                labeled_pass_correct += 1
            else:
                mismatches.append(
                    {"check_id": check_id, "expected": "pass", "actual": actual}
                )

        for check_id in sorted(expected_unavailable):
            actual = by_id[check_id]["outcome"] if check_id in by_id else "missing"
            labeled_total += 1
            labeled_unavailable_total += 1
            if actual == "barrier":
                fp += 1
                mismatches.append(
                    {"check_id": check_id, "expected": "unavailable", "actual": actual}
                )
            elif actual == "unavailable":
                labeled_correct += 1
                labeled_unavailable_correct += 1
            else:
                mismatches.append(
                    {"check_id": check_id, "expected": "unavailable", "actual": actual}
                )

        if case.get("expect_no_score") and score_result.score is not None:
            mismatches.append(
                {"check_id": "__score__", "expected": "no numeric score", "actual": score_result.score}
            )
        if case.get("expect_no_score") is False and score_result.score is None:
            mismatches.append(
                {"check_id": "__score__", "expected": "numeric score", "actual": None}
            )

        actual_scores.append(score_result.score)
        per_case.append(
            {
                "case_id": case_id,
                "assessed_checks": score_result.assessed_checks,
                "total_checks": score_result.total_checks,
                "coverage_percent": score_result.coverage_percent,
                "coverage_status": score_result.coverage_status,
                "score": score_result.score,
                "score_label": score_result.score_label,
                "barrier_checks": sorted(actual_barriers),
                "mismatches": mismatches,
            }
        )

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0

    return {
        "cases": len(cases),
        "labeled_checks": labeled_total,
        "labeled_check_accuracy": round(labeled_correct / labeled_total, 4) if labeled_total else None,
        "barrier_precision": round(precision, 4),
        "barrier_recall": round(recall, 4),
        "barrier_f1": round(f1, 4),
        "barrier_counts": {"tp": tp, "fp": fp, "fn": fn},
        "labeled_pass_accuracy": (
            round(labeled_pass_correct / labeled_pass_total, 4) if labeled_pass_total else None
        ),
        "labeled_unavailable_accuracy": (
            round(labeled_unavailable_correct / labeled_unavailable_total, 4)
            if labeled_unavailable_total
            else None
        ),
        "score_invariants_passed": not invariant_failures,
        "score_invariant_failures": invariant_failures,
        "per_case": per_case,
    }


# ---------------------------------------------------------------------------
# Retrieval evaluation: curated key/category baseline vs BM25 top-k
# ---------------------------------------------------------------------------

TOKEN_PATTERN = re.compile(r"[a-z0-9]+")
STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with",
    "is", "are", "be", "as", "by", "at", "this", "that", "it", "its",
}


def tokenize(text: str) -> list[str]:
    return [
        token
        for token in TOKEN_PATTERN.findall((text or "").lower())
        if token not in STOPWORDS
    ]


class BM25Index:
    """Minimal Okapi BM25 index (k1=1.5, b=0.75) for the evaluation baseline."""

    def __init__(self, documents: list[tuple[str, str]], k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.ids = [doc_id for doc_id, _ in documents]
        self.tokenized = [tokenize(text) for _, text in documents]
        self.avgdl = sum(len(t) for t in self.tokenized) / max(len(self.tokenized), 1)
        self.df: Counter[str] = Counter()
        for tokens in self.tokenized:
            for term in set(tokens):
                self.df[term] += 1
        self.n = len(documents)
        self.tf = [Counter(tokens) for tokens in self.tokenized]
        self.doc_len = [len(tokens) for tokens in self.tokenized]

    def search(self, query: str, k: int = 2) -> list[str]:
        terms = tokenize(query)
        scores = []
        for index, doc_id in enumerate(self.ids):
            score = 0.0
            for term in terms:
                freq = self.tf[index].get(term, 0)
                if not freq:
                    continue
                df = self.df.get(term, 0)
                idf = math.log(1 + (self.n - df + 0.5) / (df + 0.5))
                denom = freq + self.k1 * (
                    1 - self.b + self.b * self.doc_len[index] / max(self.avgdl, 1e-9)
                )
                score += idf * (freq * (self.k1 + 1)) / denom
            scores.append((score, doc_id))
        scores.sort(key=lambda item: (-item[0], item[1]))
        return [doc_id for score, doc_id in scores[:k] if score > 0]


def prf(tp: int, retrieved: int, relevant: int) -> dict:
    precision = tp / retrieved if retrieved else 0.0
    recall = tp / relevant if relevant else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def evaluate_retrieval(db) -> dict:
    guidelines = db.query(Guideline).order_by(Guideline.key.asc()).all()
    corpus = [
        (
            guideline.key,
            f"{guideline.title} {guideline.content} {guideline.category.replace('_', ' ')}",
        )
        for guideline in guidelines
    ]
    bm25 = BM25Index(corpus)

    curated_tp = curated_retrieved = curated_relevant = 0
    category_tp = category_retrieved = category_relevant = 0
    bm25_metrics = {
        k: {"tp": 0, "retrieved": 0, "relevant": 0} for k in (2, 4, 6)
    }
    query_rows = []

    for check_id, expected_keys in deterministic.CHECK_GUIDELINE_MAP.items():
        expected = list(dict.fromkeys(expected_keys))
        relevant = len(expected)

        # Curated baseline used by deterministic citations: validated mapped keys.
        curated_keys = rag_service.validate_guideline_references(db, expected)
        curated_tp += len(set(curated_keys) & set(expected))
        curated_retrieved += len(curated_keys)
        curated_relevant += relevant

        # Category-metadata baseline used for prompt context: category rows, top 2.
        category = deterministic._CHECK_CATEGORIES[check_id].value
        category_keys = [
            row.key
            for row in rag_service.retrieve_guidelines_for_category(db, category, limit=2)
        ]
        category_tp += len(set(category_keys) & set(expected))
        category_retrieved += len(category_keys)
        category_relevant += relevant

        query = deterministic.CHECK_LABELS[check_id]
        row = {
            "check_id": check_id,
            "query": query,
            "expected_keys": expected,
            "curated_keys": curated_keys,
            "category_keys": category_keys,
        }
        for k in bm25_metrics:
            found = bm25.search(query, k=k)
            bm25_metrics[k]["tp"] += len(set(found) & set(expected))
            bm25_metrics[k]["retrieved"] += len(found)
            bm25_metrics[k]["relevant"] += relevant
            if k == 2:
                row["bm25_top2_keys"] = found
        query_rows.append(row)

    return {
        "guideline_count": len(guidelines),
        "queries": len(deterministic.CHECK_GUIDELINE_MAP),
        "curated_key_baseline": prf(curated_tp, curated_retrieved, curated_relevant),
        "category_metadata_baseline": prf(category_tp, category_retrieved, category_relevant),
        "bm25": {
            f"top_{k}": prf(metrics["tp"], metrics["retrieved"], metrics["relevant"])
            for k, metrics in bm25_metrics.items()
        },
        "queries_detail": query_rows,
    }


def build_decision(assessment: dict, retrieval: dict) -> dict:
    curated = retrieval["curated_key_baseline"]
    bm25_top4 = retrieval["bm25"]["top_4"]
    return {
        "retrieval_approach": "curated_keys_and_category_metadata",
        "add_bm25_or_vector": False,
        "rationale": (
            f"The curated key baseline reaches precision {curated['precision']:.2f} / "
            f"recall {curated['recall']:.2f} on {retrieval['queries']} checks, while BM25 "
            f"top-4 reaches precision {bm25_top4['precision']:.2f} / recall "
            f"{bm25_top4['recall']:.2f}. With only {retrieval['guideline_count']} "
            "versioned guidance entries that all fit in one prompt, BM25 or vector "
            "retrieval adds complexity and failure modes without improving citation "
            "coverage."
        ),
        "assessment_mismatches": sum(len(case["mismatches"]) for case in assessment["per_case"]),
        "score_invariants_passed": assessment["score_invariants_passed"],
    }


def render_markdown(report: dict) -> str:
    assessment = report["assessment"]
    retrieval = report["retrieval"]
    decision = report["decision"]
    lines = [
        "# Samanta AI evaluation summary",
        "",
        f"Generated: {report['generated_at']}",
        "",
        "All numbers below are produced by `evaluation/evaluate.py` using the offline",
        "deterministic provider and an isolated SQLite database. No live AI provider was called.",
        "",
        "## Deterministic assessment",
        "",
        f"- Cases: {assessment['cases']}",
        f"- Labelled checks: {assessment['labeled_checks']}",
        f"- Labelled check accuracy: {assessment['labeled_check_accuracy']}",
        f"- Barrier precision: {assessment['barrier_precision']}",
        f"- Barrier recall: {assessment['barrier_recall']}",
        f"- Barrier F1: {assessment['barrier_f1']}",
        f"- Labeled pass accuracy: {assessment['labeled_pass_accuracy']}",
        f"- Labeled unavailable accuracy: {assessment['labeled_unavailable_accuracy']}",
        f"- Score invariants passed: {assessment['score_invariants_passed']}",
        "",
    ]
    if assessment["score_invariant_failures"]:
        lines.append("Score invariant failures:")
        lines.extend(f"- {failure}" for failure in assessment["score_invariant_failures"])
        lines.append("")
    lines.append("### Per-case summary")
    lines.append("")
    lines.append("| Case | Coverage | Score | Label | Mismatches |")
    lines.append("|---|---:|---:|---|---:|")
    for case in assessment["per_case"]:
        lines.append(
            f"| {case['case_id']} | {case['coverage_percent']}% | "
            f"{case['score'] if case['score'] is not None else 'none'} | "
            f"{case['score_label']} | {len(case['mismatches'])} |"
        )
    lines.extend(
        [
            "",
            "## Retrieval comparison",
            "",
            "| Strategy | Precision | Recall | F1 |",
            "|---|---:|---:|---:|",
            "| Curated key mapping | {precision} | {recall} | {f1} |".format(
                **retrieval["curated_key_baseline"]
            ),
            "| Category metadata (top 2) | {precision} | {recall} | {f1} |".format(
                **retrieval["category_metadata_baseline"]
            ),
        ]
    )
    for name in ("top_2", "top_4", "top_6"):
        metrics = retrieval["bm25"][name]
        lines.append(
            f"| BM25 {name.replace('_', ' ')} | {metrics['precision']} | "
            f"{metrics['recall']} | {metrics['f1']} |"
        )
    lines.extend(
        [
            "",
            "## Decision",
            "",
            f"- Retrieval approach: `{decision['retrieval_approach']}`",
            f"- Add BM25 or vector retrieval: `{decision['add_bm25_or_vector']}`",
            f"- Rationale: {decision['rationale']}",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset",
        type=Path,
        default=REPO_ROOT / "evaluation" / "golden_cases.json",
    )
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--markdown", type=Path, default=None)
    args = parser.parse_args()

    init_db()
    db = SessionLocal()
    try:
        rag_service.seed_guidelines(db)
        cases = load_cases(args.dataset)
        assessment = evaluate_assessment(cases, db)
        retrieval = evaluate_retrieval(db)
        report = {
            "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "mode": "deterministic_offline",
            "dataset": str(args.dataset.relative_to(REPO_ROOT)).replace("\\", "/"),
            "assessment": assessment,
            "retrieval": retrieval,
            "decision": build_decision(assessment, retrieval),
            "live_llm_evaluation": {
                "ran": False,
                "reason": "No live provider call is made by this harness; requires credentials and explicit approval.",
            },
        }
    finally:
        db.close()
        engine.dispose()
        try:
            _TMP_DB.unlink()
        except OSError:
            pass

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    if args.markdown:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(render_markdown(report), encoding="utf-8")

    summary = {
        "assessment": {
            key: report["assessment"][key]
            for key in (
                "cases",
                "labeled_checks",
                "labeled_check_accuracy",
                "barrier_precision",
                "barrier_recall",
                "barrier_f1",
                "score_invariants_passed",
            )
        },
        "retrieval": {
            "curated_key_baseline": report["retrieval"]["curated_key_baseline"],
            "category_metadata_baseline": report["retrieval"]["category_metadata_baseline"],
            "bm25": report["retrieval"]["bm25"],
        },
        "decision": report["decision"],
    }
    print(json.dumps(summary, indent=2))
    return 0 if report["assessment"]["score_invariants_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
