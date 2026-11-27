"""Étape 3 du RAG : la chaîne complète question → recherche → prompt → réponse.

On utilise LCEL (LangChain Expression Language) : `prompt | llm | parser`.
Le symbole `|` « branche » les briques entre elles, comme un tuyau.
"""

import re
from dataclasses import dataclass

from langchain_core.documents import Document
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser

from app.prompts import DEFAULT_TEMPLATE, TEMPLATES, build_prompt
from app.rag.vectorstore import DocumentStore


@dataclass
class Source:
    ref: int  # le numéro [n] utilisé dans la réponse
    doc_id: str
    filename: str
    page: int | None
    excerpt: str
    score: float


@dataclass
class Answer:
    answer: str
    sources: list[Source]
    template_id: str
    demo: bool


def format_context(chunks: list[Document]) -> str:
    """Numérote les extraits pour que le modèle puisse les citer : [1], [2]…"""
    blocks = []
    for i, doc in enumerate(chunks, start=1):
        page = doc.metadata.get("page")
        where = f"{doc.metadata.get('source')}" + (f", page {page}" if page else "")
        blocks.append(f"[{i}] ({where})\n{doc.page_content.strip()}")
    return "\n\n".join(blocks)


def demo_answer(question: str, sources: list[Source], template_name: str) -> str:
    """Réponse simulée quand aucune clé Gemini n'est configurée."""
    lines = [
        f"> 🧪 **Mode démo** (mode « {template_name} ») : aucune clé Gemini n'est configurée, "
        "voici donc directement les passages les plus pertinents trouvés par la recherche. "
        "Ajoutez `GEMINI_API_KEY` dans `backend/.env` (clé gratuite) pour obtenir une vraie réponse rédigée.",
        "",
        f"**Votre question :** {question}",
        "",
    ]
    for s in sources:
        # On retire les titres Markdown (« ## ») pour ne pas casser la mise en forme de la liste.
        excerpt = " ".join(re.sub(r"(^|\n)\s*#+\s*", r"\1", s.excerpt).split())
        if len(excerpt) > 280:
            excerpt = excerpt[:280].rsplit(" ", 1)[0] + "…"
        lines.append(f"- {excerpt} [{s.ref}]")
    return "\n".join(lines)


class RAGPipeline:
    def __init__(self, store: DocumentStore, llm: BaseChatModel | None, top_k: int):
        self.store = store
        self.llm = llm  # None = mode démo
        self.top_k = top_k

    def ask(self, question: str, template_id: str = DEFAULT_TEMPLATE, doc_ids: list[str] | None = None) -> Answer:
        template_id = template_id if template_id in TEMPLATES else DEFAULT_TEMPLATE
        demo = self.llm is None

        # 1) Recherche des passages les plus proches de la question.
        results = self.store.search(question, k=self.top_k, doc_ids=doc_ids)
        if not results:
            if not self.store.all():
                message = (
                    "Je n'ai trouvé aucun document indexé. Importez d'abord un cours (PDF, TXT ou MD) "
                    "dans le panneau de gauche, puis reposez votre question."
                )
            else:
                message = (
                    "Les documents sélectionnés n'existent plus ou ne contiennent aucun passage. "
                    "Cliquez sur « Tout inclure » dans la bibliothèque, puis reposez votre question."
                )
            return Answer(
                answer=message,
                sources=[],
                template_id=template_id,
                demo=demo,
            )

        chunks = [doc for doc, _ in results]
        sources = [
            Source(
                ref=i,
                doc_id=doc.metadata.get("doc_id", ""),
                filename=doc.metadata.get("source", "?"),
                page=doc.metadata.get("page"),
                excerpt=doc.page_content.strip(),
                score=round(float(score), 4),
            )
            for i, (doc, score) in enumerate(results, start=1)
        ]

        # 2) Génération de la réponse.
        if demo:
            text = demo_answer(question, sources, TEMPLATES[template_id].name)
        else:
            chain = build_prompt(template_id) | self.llm | StrOutputParser()
            text = chain.invoke({"context": format_context(chunks), "question": question})

        return Answer(answer=text, sources=sources, template_id=template_id, demo=demo)
