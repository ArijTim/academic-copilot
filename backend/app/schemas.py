"""Formes des données échangées avec l'API (validées par Pydantic).

Si le frontend envoie une question vide ou trop longue, FastAPI renvoie
automatiquement une erreur 422 claire, sans qu'on écrive une seule ligne de vérification.
"""

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000, examples=["Comment fonctionne le rattrapage ?"])
    template_id: str = Field(default="answer", examples=["answer", "explain", "summarize", "quiz"])
    document_ids: list[str] | None = Field(default=None, description="Limiter la recherche à ces documents.")


class SourceOut(BaseModel):
    ref: int
    doc_id: str
    filename: str
    page: int | None
    excerpt: str
    score: float


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceOut]
    template_id: str
    demo: bool


class DocumentOut(BaseModel):
    id: str
    filename: str
    pages: int
    chunks: int
    origin: str
    created_at: str


class PromptOut(BaseModel):
    id: str
    name: str
    description: str
    icon: str
    placeholder: str


class HealthOut(BaseModel):
    status: str
    demo_mode: bool
    chat_model: str | None
    admin_required: bool  # l'import/suppression exige-t-il un code ?
    documents: int
    chunks: int
