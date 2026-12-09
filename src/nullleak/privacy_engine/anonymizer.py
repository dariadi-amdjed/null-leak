"""Replace detected entities with request-scoped placeholders."""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Any


def _safe_label(label: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "_", label.upper()).strip("_") or "PII"


def anonymize(text: str, entities: list[dict[str, Any]]) -> tuple[str, dict[str, str]]:
    """Return anonymized text and a placeholder-to-original map."""
    valid: list[dict[str, Any]] = []
    for entity in entities:
        start, end = int(entity["start"]), int(entity["end"])
        value = str(entity["text"])
        if not value:
            continue
        if 0 <= start < end <= len(text) and text[start:end] == value:
            valid.append({**entity, "start": start, "end": end})
            continue

        # Recover from stale/off-by-one offsets when the detected value occurs
        # in the source. Pick the closest occurrence so repeated values remain
        # associated with the detector's approximate location.
        occurrences: list[int] = []
        search_from = 0
        while (found_at := text.find(value, search_from)) != -1:
            occurrences.append(found_at)
            search_from = found_at + 1
        if occurrences:
            corrected_start = min(occurrences, key=lambda position: abs(position - start))
            valid.append({
                **entity,
                "start": corrected_start,
                "end": corrected_start + len(value),
            })
    valid.sort(key=lambda item: (item["start"], item["end"]))
    # Resolve overlaps deterministically, keeping the first (leftmost) entity.
    non_overlapping: list[dict[str, Any]] = []
    last_end = -1
    for entity in valid:
        if entity["start"] >= last_end:
            non_overlapping.append(entity)
            last_end = entity["end"]

    counts: defaultdict[str, int] = defaultdict(int)
    replacements: list[tuple[int, int, str, str]] = []
    mapping: dict[str, str] = {}
    for entity in non_overlapping:
        kind = _safe_label(str(entity["label"]))
        counts[kind] += 1
        placeholder = f"[{kind}_{counts[kind]}]"
        original = str(entity["text"])
        replacements.append((entity["start"], entity["end"], placeholder, original))
        mapping[placeholder] = original

    anonymized = text
    for start, end, placeholder, _ in reversed(replacements):
        anonymized = anonymized[:start] + placeholder + anonymized[end:]
    return anonymized, mapping
