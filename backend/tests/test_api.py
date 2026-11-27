"""Tests de l'API REST, comme si on était le frontend."""

from .conftest import make_pdf


def test_health_reports_demo_mode_and_samples(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["demo_mode"] is True
    assert body["documents"] == 1  # le document d'exemple est indexé au démarrage


def test_prompts_list(client):
    ids = [p["id"] for p in client.get("/api/prompts").json()]
    assert ids == ["answer", "explain", "summarize", "quiz"]


def test_upload_list_delete_cycle(client):
    r = client.post("/api/documents", files={"file": ("cours.pdf", make_pdf("Les reseaux de neurones"), "application/pdf")})
    assert r.status_code == 201, r.text
    doc = r.json()
    assert doc["filename"] == "cours.pdf" and doc["pages"] == 1 and doc["origin"] == "upload"

    names = [d["filename"] for d in client.get("/api/documents").json()]
    assert "cours.pdf" in names and "regles.md" in names

    # Même nom → conflit
    dup = client.post("/api/documents", files={"file": ("cours.pdf", make_pdf("x"), "application/pdf")})
    assert dup.status_code == 409

    assert client.delete(f"/api/documents/{doc['id']}").status_code == 204
    assert client.delete(f"/api/documents/{doc['id']}").status_code == 404


def test_upload_rejects_unsupported_type(client):
    r = client.post("/api/documents", files={"file": ("photo.png", b"\x89PNG", "image/png")})
    assert r.status_code == 415


def test_chat_returns_answer_with_sources(client):
    r = client.post("/api/chat", json={"question": "Quand a lieu le rattrapage ?", "template_id": "answer"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["demo"] is True
    assert body["sources"][0]["filename"] == "regles.md"
    assert "juin" in body["sources"][0]["excerpt"]


def test_chat_validation(client):
    assert client.post("/api/chat", json={"question": ""}).status_code == 422
    assert client.post("/api/chat", json={"question": "ok", "template_id": "inconnu"}).status_code == 422


def test_cors_allows_frontend(client):
    r = client.options(
        "/api/chat",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_demo_search_ignores_stopwords(client):
    """La question « Quelles sont les conditions… » doit trouver le bon document."""
    client.post("/api/documents", files={"file": ("ml.md", "Les réseaux de neurones sont utilisés pour les images et les textes.".encode(), "text/markdown")})
    body = client.post("/api/chat", json={"question": "Quelles sont les conditions pour passer au rattrapage ?"}).json()
    assert body["sources"][0]["filename"] == "regles.md"


def test_startup_survives_embedding_errors(settings, monkeypatch):
    """Une clé Gemini invalide ne doit pas empêcher l'API de démarrer."""
    from fastapi.testclient import TestClient

    from app.main import create_app
    from app.rag.providers import HashingEmbeddings

    def boom(self, texts):
        raise RuntimeError("401 clé invalide")

    monkeypatch.setattr(HashingEmbeddings, "embed_documents", boom)
    with TestClient(create_app(settings)) as c:
        body = c.get("/api/health").json()
    assert body["status"] == "ok" and body["documents"] == 0


def test_admin_token_protects_library(settings):
    from fastapi.testclient import TestClient

    from app.main import create_app

    settings.admin_token = "code-secret"
    with TestClient(create_app(settings)) as c:
        assert c.get("/api/health").json()["admin_required"] is True
        file = {"file": ("a.md", b"Un cours de test", "text/markdown")}
        assert c.post("/api/documents", files=file).status_code == 401
        bad = c.post("/api/documents", files=file, headers={"X-Admin-Token": "mauvais"})
        assert bad.status_code == 401
        ok = c.post("/api/documents", files=file, headers={"X-Admin-Token": "code-secret"})
        assert ok.status_code == 201
        doc_id = ok.json()["id"]
        assert c.delete(f"/api/documents/{doc_id}").status_code == 401
        assert c.delete(f"/api/documents/{doc_id}", headers={"X-Admin-Token": "code-secret"}).status_code == 204
        # La lecture et le chat restent publics.
        assert c.get("/api/documents").status_code == 200


def test_chat_rate_limit(settings):
    from fastapi.testclient import TestClient

    from app.main import create_app

    settings.chat_rate_limit = 2
    with TestClient(create_app(settings)) as c:
        codes = [c.post("/api/chat", json={"question": "rattrapage ?"}).status_code for _ in range(3)]
        assert codes == [200, 200, 429]
        # Un faux X-Forwarded-For (écrit par le visiteur) ne contourne pas la limite.
        spoof = c.post("/api/chat", json={"question": "rattrapage ?"}, headers={"X-Forwarded-For": "1.2.3.4, testclient"})
        assert spoof.status_code == 429


def test_provider_error_is_not_leaked(client, monkeypatch):
    from app.rag.pipeline import RAGPipeline

    def boom(*args, **kwargs):
        raise RuntimeError("429 RESOURCE_EXHAUSTED détail-interne")

    monkeypatch.setattr(RAGPipeline, "ask", boom)
    r = client.post("/api/chat", json={"question": "rattrapage ?"})
    assert r.status_code == 502
    assert "Quota" in r.json()["detail"] and "détail-interne" not in r.json()["detail"]
