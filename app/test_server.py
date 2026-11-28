from server import app


def test_health():
    response = app.test_client().get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_root_defaults():
    response = app.test_client().get("/")

    assert response.status_code == 200
    body = response.get_json()
    assert body["service"] == "cicd"
    assert body["color"] == "blue"
    assert body["version"] == "dev"


def test_root_reads_color_and_version(monkeypatch):
    monkeypatch.setenv("COLOR", "green")
    monkeypatch.setenv("APP_VERSION", "abc123")

    body = app.test_client().get("/").get_json()

    assert body["color"] == "green"
    assert body["version"] == "abc123"
