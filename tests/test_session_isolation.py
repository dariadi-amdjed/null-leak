from nullleak.privacy_engine.restorer import restore
from nullleak.privacy_engine.session_store import SessionStore


def test_session_mappings_are_isolated_and_deleted() -> None:
    store = SessionStore()
    first = store.create({"[PERSON_1]": "Alice"})
    second = store.create({"[PERSON_1]": "Bob"})
    assert restore("Hello [PERSON_1]", store.get(first)) == "Hello Alice"
    assert restore("Hello [PERSON_1]", store.get(second)) == "Hello Bob"
    store.delete(first)
    assert first != second
    assert store.get(second)["[PERSON_1]"] == "Bob"
