"""Product coding and cue plans describe content, never efficacy or permission."""
import hashlib
import json

VERSION = "behavior-v1"
CUES = {"open_quest": "I open this quest", "after_breakfast": "I finish breakfast",
        "after_work": "I finish work or study"}


def quest_hash(q) -> str:
    return hashlib.sha256(json.dumps([q.title, q.description, q.expected_outcome, q.completion_criteria],
                                    ensure_ascii=False).encode()).hexdigest()


def first_step(q) -> str:
    lines = [line.strip() for line in (q.description or "").splitlines() if line.strip()]
    step = (lines or q.completion_criteria or [q.title])[0]
    return step if len(step) <= 500 else q.title  # Keep qualifications intact rather than truncating an instruction.


def support_trace(action: str, steps: tuple[str, ...]) -> dict:
    # A copied instruction is not necessarily a demonstration; a smaller task is not a graded sequence.
    return {"catalogue_version": VERSION, "classification": "product_coding_candidate",
            "bct_codes": ["4.1"] if action not in ("none", "acknowledge") and steps else [],
            "delivery": "foreground", "efficacy": "not_established"}
