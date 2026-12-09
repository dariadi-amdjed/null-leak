from nullleak.privacy_engine.anonymizer import anonymize


def test_anonymize_replaces_from_end_and_preserves_surrounding_text() -> None:
    text = "Email alex@example.com, name Alex."
    entities = [
        {"text": "alex@example.com", "label": "EMAIL", "start": 6, "end": 23},
        {"text": "Alex", "label": "FIRSTNAME", "start": 30, "end": 34},
    ]
    anonymized, mapping = anonymize(text, entities)
    assert anonymized == "Email [EMAIL_1], name [FIRSTNAME_1]."
    assert mapping == {"[EMAIL_1]": "alex@example.com", "[FIRSTNAME_1]": "Alex"}


def test_overlapping_or_invalid_entities_are_ignored() -> None:
    text = "hello"
    result, mapping = anonymize(text, [
        {"text": "ell", "label": "NAME", "start": 1, "end": 4},
        {"text": "llo", "label": "NAME", "start": 2, "end": 5},
        {"text": "wrong", "label": "EMAIL", "start": 0, "end": 5},
    ])
    assert result == "h[NAME_1]o"
    assert mapping == {"[NAME_1]": "ell"}
