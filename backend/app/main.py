"""Point d'entrée de l'API.

Lancer en local :  uvicorn app.main:app --reload --port 8000
Documentation interactive :  http://localhost:8000/docs
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.deps import RateLimiter
from app.api.routes import router
from app.config import Settings, get_settings
from app.rag.loader import SUPPORTED_EXTENSIONS, UnsupportedFileError, load_path, split_documents
from app.rag.pipeline import RAGPipeline
from app.rag.providers import embeddings_signature, get_chat_model, get_embeddings
from app.rag.vectorstore import DocumentStore, DuplicateDocumentError

log = logging.getLogger("academic_copilot")


def index_samples(store: DocumentStore, settings: Settings) -> None:
    """Indexe les documents de `data/sample/` qui ne le sont pas encore.

    Utile en hébergement gratuit (disque effacé à chaque redémarrage) :
    les cours placés ici sont toujours disponibles.
    """
    if not settings.sample_dir.exists():
        return
    for path in sorted(settings.sample_dir.iterdir()):
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS or store.find_by_filename(path.name):
            continue
        try:
            pages = load_path(path)
        except UnsupportedFileError as exc:
            log.warning("Document d'exemple ignoré %s : %s", path.name, exc)
            continue
        chunks = split_documents(pages, settings.chunk_size, settings.chunk_overlap)
        try:
            store.add(path.name, pages=len(pages), chunks=chunks, origin="sample")
        except DuplicateDocumentError:
            continue
        except Exception as exc:
            # Ex. clé Gemini invalide ou quota gratuit atteint : l'API démarre quand
            # même (et /api/health répond), on signale juste le problème.
            log.warning("Impossible d'indexer %s (clé Gemini valide ? quota atteint ?) : %s", path.name, exc)
            return
        log.info("Indexé : %s (%d morceaux)", path.name, len(chunks))


def create_app(settings: Settings | None = None) -> FastAPI:
    """« Usine » à application : les tests peuvent passer leurs propres réglages."""
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Exécuté une fois au démarrage du serveur.
        store = DocumentStore(settings.storage_dir, get_embeddings(settings), embeddings_signature(settings))
        index_samples(store, settings)
        app.state.settings = settings
        app.state.store = store
        app.state.pipeline = RAGPipeline(store, get_chat_model(settings), settings.top_k)
        app.state.chat_limiter = RateLimiter(settings.chat_rate_limit)
        log.info("Academic Copilot prêt (mode %s)", "démo" if settings.demo_mode else f"Gemini {settings.chat_model}")
        if not settings.admin_token.strip():
            log.warning("ADMIN_TOKEN non défini : tout le monde peut importer/supprimer des documents.")
        yield

    app = FastAPI(
        title="Academic Copilot API",
        description="Assistant universitaire RAG : réponses sourcées à partir de documents de cours.",
        version="1.0.0",
        lifespan=lifespan,
    )
    # CORS : autorise le frontend (autre adresse) à appeler l'API.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_list,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type", "X-Admin-Token"],
    )
    app.include_router(router)

    @app.get("/", include_in_schema=False)
    def root():
        return {"name": "Academic Copilot API", "docs": "/docs", "health": "/api/health"}

    return app


logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(name)s  %(message)s")
app = create_app()
