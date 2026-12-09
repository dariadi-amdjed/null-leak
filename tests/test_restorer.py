from nullleak.privacy_engine.restorer import restore


def test_restore_known_placeholders_and_preserve_unknown() -> None:
    result = restore("Hi [PERSON_1], email [EMAIL_1], [PERSON_9]", {
        "[PERSON_1]": "Alex", "[EMAIL_1]": "alex@example.com",
    })
    assert result == "Hi Alex, email alex@example.com, [PERSON_9]"
