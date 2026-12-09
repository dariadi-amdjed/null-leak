"""ONNX token-classification inference and BIO span decoding."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from threading import Lock
from typing import Any

import numpy as np

EMAIL_RE = re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")


def _merge_adjacent_spans(text: str, spans: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Merge fragmented/adjacent spans when they clearly form one entity."""
    if not spans:
        return []
    merged: list[dict[str, Any]] = [dict(spans[0])]
    for span in spans[1:]:
        prev = merged[-1]
        gap_start, gap_end = int(prev["end"]), int(span["start"])
        if gap_end < gap_start:
            continue
        gap = text[gap_start:gap_end]
        combined_start, combined_end = int(prev["start"]), int(span["end"])
        combined_text = text[combined_start:combined_end]
        prev_label = str(prev["label"])
        cur_label = str(span["label"])
        should_merge = False
        new_label = prev_label

        if gap == "":
            should_merge = prev_label == cur_label or bool(EMAIL_RE.fullmatch(combined_text))
        elif len(gap) <= 2 and all(ch in "@._+- " for ch in gap):
            if EMAIL_RE.fullmatch(combined_text):
                should_merge = True
                new_label = "EMAIL"
            elif prev_label == cur_label:
                should_merge = True

        if should_merge:
            if EMAIL_RE.fullmatch(combined_text):
                new_label = "EMAIL"
            prev["end"] = combined_end
            prev["text"] = combined_text
            prev["label"] = new_label
        else:
            merged.append(dict(span))

    for span in merged:
        value = str(span["text"])
        if EMAIL_RE.fullmatch(value):
            span["label"] = "EMAIL"

    # Deterministic email fallback: ensure full email addresses in source text
    # are captured as single EMAIL spans, even if tokenization/model fragmented them.
    email_spans = []
    for m in EMAIL_RE.finditer(text):
        email_spans.append({"text": m.group(0), "label": "EMAIL", "start": m.start(), "end": m.end()})
    if email_spans:
        filtered = []
        for span in merged:
            s0, s1 = int(span["start"]), int(span["end"])
            overlaps_email = any(not (s1 <= e["start"] or s0 >= e["end"]) for e in email_spans)
            if overlaps_email and str(span["label"]) != "EMAIL":
                continue
            if overlaps_email and not EMAIL_RE.fullmatch(str(span["text"])):
                continue
            filtered.append(span)
        for e in email_spans:
            if not any(int(s["start"]) == e["start"] and int(s["end"]) == e["end"] for s in filtered):
                filtered.append(e)
        merged = sorted(filtered, key=lambda x: (int(x["start"]), int(x["end"])))
    return merged


class PIIDetector:
    """Load the bundled token classifier once and detect PII spans."""

    def __init__(self, model_dir: str | Path | None = None) -> None:
        self.model_dir = Path(model_dir or os.getenv("NULLLEAK_MODEL_DIR", "model_onnx")).resolve()
        labels_path = self.model_dir / "labels.json"
        with labels_path.open(encoding="utf-8") as label_file:
            self.label2id: dict[str, int] = json.load(label_file)
        self.id2label = {index: label for label, index in self.label2id.items()}

        # Imported only when the real detector is constructed; API tests can inject a mock.
        from optimum.onnxruntime import ORTModelForTokenClassification
        from transformers import AutoTokenizer

        self.tokenizer = AutoTokenizer.from_pretrained(str(self.model_dir), local_files_only=True)
        self.model = ORTModelForTokenClassification.from_pretrained(
            str(self.model_dir), local_files_only=True
        )

    def detect(self, text: str) -> list[dict[str, Any]]:
        if not text:
            return []
        encoded = self.tokenizer(
            text,
            return_tensors="np",
            truncation=True,
            max_length=512,
            return_offsets_mapping=True,
            return_special_tokens_mask=True,
        )
        offsets = encoded.pop("offset_mapping")[0].tolist()
        special_mask = encoded.pop("special_tokens_mask")[0].tolist()
        outputs = self.model(**encoded)
        logits = outputs.logits
        if hasattr(logits, "detach"):
            logits = logits.detach().cpu().numpy()
        predictions = np.asarray(logits)[0].argmax(axis=-1).tolist()

        spans: list[dict[str, Any]] = []
        active_label: str | None = None
        active_start = active_end = 0

        def flush() -> None:
            nonlocal active_label, active_start, active_end
            if active_label is not None and active_end > active_start:
                spans.append({
                    "text": text[active_start:active_end],
                    "label": active_label,
                    "start": active_start,
                    "end": active_end,
                })
            active_label = None

        for token_id, (start, end), is_special in zip(predictions, offsets, special_mask):
            start, end = int(start), int(end)
            if int(is_special) == 1 or start == end:
                continue
            start = max(0, min(start, len(text)))
            end = max(0, min(end, len(text)))
            if end <= start:
                continue
            tag = self.id2label.get(int(token_id), "O")
            if tag == "O" or "-" not in tag:
                flush()
                continue
            prefix, entity_type = tag.split("-", 1)
            if active_label is None:
                active_label, active_start, active_end = entity_type, start, end
                continue
            if entity_type != active_label:
                flush()
                active_label, active_start, active_end = entity_type, start, end
                continue
            if prefix == "B" and start > active_end:
                # B- of same type after gap usually starts a new entity.
                gap = text[active_end:start]
                if gap.strip():
                    flush()
                    active_label, active_start, active_end = entity_type, start, end
                    continue
            if start <= active_end:
                active_end = max(active_end, end)
            else:
                gap = text[active_end:start]
                if len(gap) <= 1 and gap not in " \t\n\r,;:!?()[]{}<>\"'":
                    active_end = end
                else:
                    flush()
                    active_label, active_start, active_end = entity_type, start, end
        flush()
        return _merge_adjacent_spans(text, spans)


_detector: PIIDetector | None = None
_detector_lock = Lock()


def get_detector() -> PIIDetector:
    """Return the process-wide detector, initializing it once on demand."""
    global _detector
    if _detector is None:
        with _detector_lock:
            if _detector is None:
                _detector = PIIDetector()
    return _detector


def detect(text: str) -> list[dict[str, Any]]:
    """Detect entities using the process-wide ONNX model."""
    return get_detector().detect(text)
