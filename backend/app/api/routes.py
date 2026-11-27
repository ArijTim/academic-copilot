"""Les routes de l'API REST.

Les fonctions sont « def » (et non « async def ») car elles font des calculs
bloquants (lecture de PDF, embeddings, appel Gemini) : FastAPI les exécute
alors dans un thread séparé, et le serveur reste réactif.
"""

import logging
from dataclasses import asdict

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.config import Settings
from app.prompts import TEMPLATES
from app.rag.loader import UnsupportedFileError, load_bytes, split_documents
from app.rag.pipeline import RAGPipeline
from app.rag.providers import describe_provider_error
from app.rag.vectorstore import DocumentStore, DuplicateDocumentError
from app.schemas import ChatRequest, ChatResponse, DocumentOut, HealthOut, PromptOut

from .deps import get_app_settings, get_pipeline, get_store, limit_chat, require_admin

log = logging.getLogger("academic_copilot")
router = APIRouter(prefix="/api")


@router.get("/health", response_model=HealthOut, tags=["système"])
def health(store: DocumentStore = Depends(get_store), settings: Settings = Depends(get_app_settings)):
    return HealthOut(
        status="ok",
        demo_mode=settings.demo_mode,
        chat_model=None if settings.demo_mode else settings.chat_model,
        admin_required=bool(settings.admin_token.strip()),
        documents=len(store.all()),
        chunks=store.chunk_count,
    )


@router.get("/prompts", response_model=list[PromptOut], tags=["prompts"])
def list_prompts():
    return [PromptOut(**{k: v for k, v in asdict(t).items() if k != "instructions"}) for t in TEMPLATES.values()]


@router.get("/documents", response_model=list[DocumentOut], tags=["documents"])
def list_documents(store: DocumentStore = Depends(get_store)):
    return [DocumentOut(**asdict(d)) for d in store.all()]


@router.post(
    "/documents",
    response_model=DocumentOut,
    status_code=status.HTTP_201_CREATED,
    tags=["documents"],
    dependencies=[Depends(require_admin)],
)
def upload_document(
    file: UploadFile = File(..., description="Fichier PDF, TXT ou MD"),
    store: DocumentStore = Depends(get_store),
    settings: Settings = Depends(get_app_settings),
):
    filename = file.filename or "document"
    duplicate = HTTPException(
        status.HTTP_409_CONFLICT, f"« {filename} » est déjà indexé. Supprimez-le d'abord pour le remplacer."
    )
    if store.find_by_filename(filename):
        raise duplicate  # vérification rapide, avant même de lire le fichier

    max_bytes = settings.max_upload_mb * 1024 * 1024
    data = file.file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, f"Fichier trop volumineux (max {settings.max_upload_mb} Mo).")
    try:
        pages = load_bytes(data, filename)
    except UnsupportedFileError as exc:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, str(exc)) from exc

    chunks = split_documents(pages, settings.chunk_size, settings.chunk_overlap)
    try:
        info = store.add(filename, pages=len(pages), chunks=chunks, origin="upload")
    except DuplicateDocumentError as exc:  # import simultané du même fichier
        raise duplicate from exc
    except Exception as exc:  # ex. clé Gemini invalide ou quota dépassé
        # Le détail technique va dans les logs, pas dans la réponse au navigateur.
        log.exception("Échec de l'indexation de %s", filename)
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, describe_provider_error(exc)) from exc
    return DocumentOut(**asdict(info))


@router.delete(
    "/documents/{doc_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["documents"],
    dependencies=[Depends(require_admin)],
)
def delete_document(doc_id: str, store: DocumentStore = Depends(get_store)):
    if not store.delete(doc_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document introuvable.")


@router.post("/chat", response_model=ChatResponse, tags=["chat"], dependencies=[Depends(limit_chat)])
def chat(req: ChatRequest, pipeline: RAGPipeline = Depends(get_pipeline)):
    if req.template_id not in TEMPLATES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Template inconnu : {req.template_id}")
    try:
        result = pipeline.ask(req.question.strip(), req.template_id, req.document_ids)
    except Exception as exc:  # erreur réseau / Gemini
        log.exception("Échec de la génération de réponse")
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, describe_provider_error(exc)) from exc
    return ChatResponse(**asdict(result))
