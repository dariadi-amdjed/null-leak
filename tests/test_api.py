from fastapi.testclient import TestClient

from nullleak.api.main import app


class FakeDetector:
    def detect(self, text: str) -> list[dict[str, object]]:
        value = "alex@example.com"
        start = text.index(value)
        return [{"text": value, "label": "EMAIL", "start": start, "end": start + len(value)}]


class FakeProvider:
    async def generate(self, prompt: str) -> str:
        assert "alex@example.com" not in prompt
        return f"I will contact {prompt.split('[EMAIL_1]')[0]}[EMAIL_1]"


def test_chat_endpoint_with_mocked_dependencies(monkeypatch) -> None:
    monkeypatch.setattr("nullleak.api.main._detector", lambda: FakeDetector())
    app.state.provider = FakeProvider()
    with TestClient(app) as client:
        response = client.post("/chat", json={"message": "Contact alex@example.com"})
    app.state.provider = None
    assert response.status_code == 200
    data = response.json()
    assert data["anonymized_message"] == "Contact [EMAIL_1]"
    assert data["final_response"] == "I will contact Contact alex@example.com"
