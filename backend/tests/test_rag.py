"""Tests des briques RAG, sans passer par l'API."""

import pytest
from langchain_core.documents import Document

from app.prompts import TEMPLATES, build_prompt
from app.rag.loader import UnsupportedFileError, load_bytes, split_documents
from app.rag.pipeline import RAGPipeline, format_context
from app.rag.providers import HashingEmbeddings
from app.rag.vectorstore import DocumentStore

from .conftest import make_pdf


def test_load_text_keeps_filename():
    pages = load_bytes("Bonjour le monde".encode(), "cours.txt")
    assert pages[0].metadata == {"source": "cours.txt", "page": None}


def test_load_pdf_keeps_page_numbers():
    pages = load_bytes(make_pdf("Le gradient descend la pente"), "cours.pdf")
    assert pages[0].metadata["page"] == 1
    assert "gradient" in pages[0].page_content


@pytest.mark.parametrize("name,data", [("image.png", b"x"), ("vide.txt", b"   ")])
def test_load_rejects_bad_files(name, data):
    with pytest.raises(UnsupportedFileError):
        load_bytes(data, name)


def test_split_respects_chunk_size():
    page = Document(page_content="mot " * 500, metadata={"source": "a.txt", "page": None})
    chunks = split_documents([page], chunk_size=100, chunk_overlap=10)
    assert len(chunks) > 10
    assert all(len(c.page_content) <= 100 for c in chunks)
    assert chunks[3].metadata["source"] == "a.txt"


def test_hashing_embeddings_find_related_text():
    emb = HashingEmbeddings()
    q = emb.embed_query("rattrapage en juin")
    near, far = emb.embed_documents(["La session de rattrapage est en juin", "Les forêts aléatoires"])
    dot = lambda a, b: sum(x * y for x, y in zip(a, b))  # noqa: E731
    assert dot(q, near) > dot(q, far)


def _store(tmp_path) -> DocumentStore:
    return DocumentStore(tmp_path, HashingEmbeddings(), "demo-hashing-512")


def _chunk(text, src):
    return Document(page_content=text, metadata={"source": src, "page": 1})


def test_store_add_search_delete_and_reload(tmp_path):
    store = _store(tmp_path)
    a = store.add("a.md", 1, [_chunk("Le surapprentissage et la régularisation", "a.md")], "upload")
    b = store.add("b.md", 1, [_chunk("Inscription administrative en juillet", "b.md")], "upload")

    top = store.search("régularisation surapprentissage", k=1)
    assert top[0][0].metadata["doc_id"] == a.id

    # Filtre par document
    only_b = store.search("régularisation", k=2, doc_ids=[b.id])
    assert {d.metadata["doc_id"] for d, _ in only_b} == {b.id}

    # Rechargement depuis le disque
    reloaded = _store(tmp_path)
    assert {d.filename for d in reloaded.all()} == {"a.md", "b.md"}

    assert reloaded.delete(a.id)
    assert all(d.metadata["doc_id"] != a.id for d, _ in reloaded.search("régularisation", k=5))
    assert reloaded.delete(b.id)
    assert reloaded.search("quoi", k=3) == []


def test_store_resets_when_embedding_model_changes(tmp_path):
    _store(tmp_path).add("a.md", 1, [_chunk("texte", "a.md")], "upload")
    other = DocumentStore(tmp_path, HashingEmbeddings(), "gemini:gemini-embedding-001:768")
    assert other.all() == []


def test_pipeline_demo_returns_numbered_sources(tmp_path):
    store = _store(tmp_path)
    store.add("a.md", 1, [_chunk("La session de rattrapage a lieu en juin", "a.md")], "upload")
    result = RAGPipeline(store, llm=None, top_k=3).ask("Quand a lieu le rattrapage ?", "quiz")
    assert result.demo is True
    assert result.template_id == "quiz"
    assert result.sources[0].ref == 1 and result.sources[0].filename == "a.md"
    assert "[1]" in result.answer


def test_pipeline_without_documents(tmp_path):
    result = RAGPipeline(_store(tmp_path), llm=None, top_k=3).ask("Bonjour ?")
    assert result.sources == []
    assert "Importez" in result.answer


def test_prompt_templates_have_placeholders():
    ctx = format_context([_chunk("Texte", "a.md")])
    assert ctx.startswith("[1] (a.md, page 1)")
    for tid in TEMPLATES:
        messages = build_prompt(tid).format_messages(context=ctx, question="Q ?")
        assert "[1]" in messages[1].content and "Q ?" in messages[1].content
        assert "Cite tes sources" in messages[0].content


def test_pipeline_with_llm_uses_prompt_chain(tmp_path):
    """Chemin « réel » (avec modèle) testé avec un faux modèle LangChain."""
    from langchain_core.language_models.fake_chat_models import FakeListChatModel

    store = _store(tmp_path)
    store.add("a.md", 1, [_chunk("La session de rattrapage a lieu en juin", "a.md")], "upload")
    llm = FakeListChatModel(responses=["Le rattrapage a lieu en juin [1]."])
    result = RAGPipeline(store, llm=llm, top_k=2).ask("Quand a lieu le rattrapage ?")
    assert result.demo is False
    assert result.answer == "Le rattrapage a lieu en juin [1]."
    assert result.sources[0].filename == "a.md"


def test_gemini_providers_build_without_network():
    from app.config import Settings
    from app.rag.providers import embeddings_signature, get_chat_model, get_embeddings

    s = Settings(_env_file=None, gemini_api_key="fausse-cle-de-test")
    assert s.demo_mode is False
    assert type(get_chat_model(s)).__name__ == "ChatGoogleGenerativeAI"
    emb = get_embeddings(s)
    assert type(emb).__name__ == "NormalizedEmbeddings"
    assert type(emb.inner).__name__ == "GoogleGenerativeAIEmbeddings"
    assert embeddings_signature(s).startswith("gemini:")


def test_google_api_key_alias(monkeypatch):
    from app.config import Settings

    monkeypatch.setenv("GOOGLE_API_KEY", "cle-via-google-api-key")
    assert Settings(_env_file=None).gemini_api_key == "cle-via-google-api-key"


def test_provider_errors_are_translated():
    from app.rag.providers import describe_provider_error

    assert "Quota" in describe_provider_error(RuntimeError("429 RESOURCE_EXHAUSTED"))
    assert "Clé Gemini" in describe_provider_error(RuntimeError("400 API key not valid"))
    # Le texte brut de l'erreur n'est jamais renvoyé tel quel.
    assert "secret-interne" not in describe_provider_error(RuntimeError("secret-interne"))


def test_filter_finds_small_document_next_to_big_one(tmp_path):
    """Régression : un petit document sélectionné ne doit pas être écrasé par un gros PDF."""
    store = _store(tmp_path)
    big = [_chunk(f"Chapitre {i} : intelligence artificielle agents et rattrapage", "gros.pdf") for i in range(60)]
    store.add("gros.pdf", 60, big, "upload")
    small = store.add("petit.md", 1, [_chunk("Cuisine italienne et pâtes fraîches", "petit.md")], "upload")

    results = store.search("rattrapage agents", k=4, doc_ids=[small.id])
    assert [d.metadata["source"] for d, _ in results] == ["petit.md"]


def test_add_rejects_duplicate_filename(tmp_path):
    from app.rag.vectorstore import DuplicateDocumentError

    store = _store(tmp_path)
    store.add("a.md", 1, [_chunk("texte", "a.md")], "upload")
    with pytest.raises(DuplicateDocumentError):
        store.add("a.md", 1, [_chunk("autre", "a.md")], "upload")


def test_pipeline_explains_empty_filter(tmp_path):
    store = _store(tmp_path)
    store.add("a.md", 1, [_chunk("La session de rattrapage a lieu en juin", "a.md")], "upload")
    result = RAGPipeline(store, llm=None, top_k=3).ask("rattrapage", doc_ids=["id-inexistant"])
    assert result.sources == [] and "Tout inclure" in result.answer


def test_normalized_embeddings_have_unit_length():
    from app.rag.providers import NormalizedEmbeddings

    class Raw:
        def embed_documents(self, texts):
            return [[3.0, 4.0] for _ in texts]

        def embed_query(self, text):
            return [0.0, 2.0]

    emb = NormalizedEmbeddings(Raw())
    assert emb.embed_documents(["a"]) == [[0.6, 0.8]]
    assert emb.embed_query("q") == [0.0, 1.0]
