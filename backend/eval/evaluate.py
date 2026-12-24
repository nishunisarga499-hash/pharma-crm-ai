"""
Evaluation script for the Pharma CRM LLM router and extraction prompt.
Runs against the real Groq model configured in backend/.env.

Usage:
    python backend/eval/evaluate.py
    python backend/eval/evaluate.py --limit 10 --delay 1.5
"""
import argparse
import sys
import time
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
import json

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.langgraph.graph import _classify  # noqa: E402
from app.langgraph.llm import get_llm  # noqa: E402
from app.langgraph.tools.log_interaction import EXTRACTION_PROMPT  # noqa: E402
from app.langgraph.utils import extract_json, get_today_ist, validate_iso_date  # noqa: E402
from app.services.interaction_service import normalize_hcp_name  # noqa: E402

EVAL_FILE = Path(__file__).resolve().parent / "messages.json"


def _resolve_expected_value(val, today_iso: str):
    if not isinstance(val, str):
        return val
    today = date.fromisoformat(today_iso)
    if val == "$TODAY":
        return today.isoformat()
    if val == "$YESTERDAY":
        return (today - timedelta(days=1)).isoformat()
    if val == "$TOMORROW":
        return (today + timedelta(days=1)).isoformat()
    if val == "$NEXT_TUESDAY":
        # Next Tuesday strictly after today (1..7 days ahead)
        days_ahead = (1 - today.weekday()) % 7
        if days_ahead == 0:
            days_ahead = 7
        return (today + timedelta(days=days_ahead)).isoformat()
    return val


def _field_matches(field: str, expected, actual) -> bool:
    if field == "hcp_name":
        return normalize_hcp_name(expected or "") == normalize_hcp_name(actual or "")
    if field in {"products", "topics", "materials"}:
        exp_set = {str(x).strip().lower() for x in (expected or [])}
        act_set = {str(x).strip().lower() for x in (actual or [])}
        return exp_set == act_set
    if field == "followup_required":
        return bool(expected) == bool(actual)
    if field in {"date", "followup_date"}:
        return expected == validate_iso_date(actual)
    if isinstance(expected, str) and isinstance(actual, str):
        return expected.strip().lower() == actual.strip().lower()
    return expected == actual


def _is_retryable_error(exc: Exception) -> bool:
    name = type(exc).__name__.lower()
    msg = str(exc).lower()
    return (
        "ratelimit" in name
        or "429" in msg
        or "rate limit" in msg
        or "apiconnection" in name
        or "timeout" in name
    )


def _invoke_with_retry(fn, label: str, max_retries: int = 4, base_delay: float = 3.0):
    for attempt in range(max_retries + 1):
        try:
            return fn()
        except Exception as exc:
            if not _is_retryable_error(exc) or attempt == max_retries:
                raise
            wait = base_delay * (2 ** attempt)
            print(f"  [{label}] {type(exc).__name__} — retrying in {wait:.1f}s ({attempt + 1}/{max_retries})...")
            time.sleep(wait)


def main():
    parser = argparse.ArgumentParser(description="Evaluate routing and extraction accuracy.")
    parser.add_argument("--limit", type=int, default=0, help="Run only first N messages (0 = all).")
    parser.add_argument("--delay", type=float, default=1.0, help="Seconds to wait between LLM calls.")
    parser.add_argument("--max-retries", type=int, default=4, help="Retries for rate-limited/transient calls.")
    parser.add_argument("--backoff", type=float, default=3.0, help="Base backoff seconds for retries.")
    args = parser.parse_args()

    messages = json.loads(EVAL_FILE.read_text(encoding="utf-8"))
    if args.limit > 0:
        messages = messages[: args.limit]

    today_iso, weekday = get_today_ist()
    print(f"Evaluating {len(messages)} messages (today IST: {today_iso}, {weekday})...\n")

    routing_correct = 0
    routing_errors = 0
    misclassified = []

    field_stats = defaultdict(lambda: [0, 0])  # [correct, total]
    extraction_invalid_json = 0
    extraction_errors = 0

    llm = get_llm()

    for item in messages:
        msg = item["message"]
        expected_action = item["expected_action"]
        item_id = item["id"]

        # 1. Routing evaluation
        try:
            predicted_action = _invoke_with_retry(
                lambda: _classify(msg),
                label=f"{item_id:02d} route",
                max_retries=args.max_retries,
                base_delay=args.backoff,
            )
        except Exception as exc:
            routing_errors += 1
            print(f"[{item_id:02d}] ROUTING ERROR: {type(exc).__name__}")
            time.sleep(args.delay)
            continue

        if predicted_action == expected_action:
            routing_correct += 1
        else:
            misclassified.append((item_id, expected_action, predicted_action, msg))

        time.sleep(args.delay)

        # 2. Field extraction evaluation (for log_interaction items with expected_fields)
        expected_fields = item.get("expected_fields")
        if expected_action == "log_interaction" and expected_fields:
            prompt = EXTRACTION_PROMPT.format(
                today=today_iso,
                weekday=weekday,
                draft_block="",
                note=msg,
            )
            try:
                resp = _invoke_with_retry(
                    lambda: llm.invoke(prompt),
                    label=f"{item_id:02d} extract",
                    max_retries=args.max_retries,
                    base_delay=args.backoff,
                )
            except Exception as exc:
                extraction_errors += 1
                print(f"[{item_id:02d}] EXTRACTION ERROR: {type(exc).__name__}")
                time.sleep(args.delay)
                continue

            extracted = extract_json(resp.content)
            if extracted is None:
                extraction_invalid_json += 1
                print(f"[{item_id:02d}] EXTRACTION INVALID JSON")
                time.sleep(args.delay)
                continue

            for field, raw_expected in expected_fields.items():
                expected_val = _resolve_expected_value(raw_expected, today_iso)
                actual_val = extracted.get(field)
                field_stats[field][1] += 1
                if _field_matches(field, expected_val, actual_val):
                    field_stats[field][0] += 1
                else:
                    print(
                        f"  [{item_id:02d}] field mismatch {field}: "
                        f"expected={expected_val!r}, got={actual_val!r}"
                    )

            time.sleep(args.delay)

    total_routed = len(messages) - routing_errors
    print("\n=== Routing Accuracy ===")
    if total_routed:
        pct = 100.0 * routing_correct / total_routed
        print(f"Correct: {routing_correct}/{total_routed} ({pct:.1f}%) | Errors: {routing_errors}")
    else:
        print("No messages successfully routed.")

    if misclassified:
        print("\nMisclassified:")
        for item_id, exp, got, msg in misclassified:
            print(f"  [{item_id:02d}] expected={exp} got={got} | {msg[:70]}")

    print("\n=== Field Extraction Accuracy ===")
    print(f"Invalid JSON: {extraction_invalid_json} | Errors: {extraction_errors}")
    print("| Field | Correct | Total | Accuracy |")
    print("|---|---:|---:|---:|")
    for field in sorted(field_stats.keys()):
        correct, total = field_stats[field]
        pct = 100.0 * correct / total if total else 0.0
        print(f"| `{field}` | {correct} | {total} | {pct:.1f}% |")


if __name__ == "__main__":
    main()
