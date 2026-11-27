"""Étape 2 du RAG : la base vectorielle (FAISS) et le registre des documents.

- FAISS stocke les vecteurs des morceaux et retrouve les plus proches.
- Le registre (`registry.json`) garde la liste lisible des documents
  (nom, nombre de pages, date…) pour l'afficher dans l'interface.
"""

import json
import threading
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings


class DuplicateDocumentError(ValueError):
    """Un document portant ce nom est déjà indexé."""


@dataclass
class DocumentInfo:
    id: str
    filename: str
    pages: int
    chunks: int
    origin: str  # "sample" (fourni avec l'app) ou "upload" (importé)
    created_at: str


class DocumentStore:
    def __init__(self, storage_dir: Path, embeddings: Embeddings, signature: str):
        self.dir = Path(storage_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.embeddings = embeddings
        self.signature = signature
        self._lock = threading.Lock()  # évite deux écritures en même temps
        self._index: FAISS | None = None
        self._docs: dict[str, DocumentInfo] = {}
        self._chunk_ids: dict[str, list[str]] = {}
        self._pending: set[str] = set()  # fichiers en cours d'indexation
        self._load()

    # --- Persistance ------------------------------------------------------
    @property
    def _registry_path(self) -> Path:
        return self.dir / "registry.json"

    def _load(self) -> None:
        if not self._registry_path.exists():
            return
        data = json.loads(self._registry_path.read_text(encoding="utf-8"))
        if data.get("signature") != self.signature:
            # L'index a été créé avec un autre modèle d'embeddings (ex. démo
            # puis Gemini) : les vecteurs sont incompatibles, on repart de zéro.
            return
        self._docs = {d["id"]: DocumentInfo(**d) for d in data["documents"]}
        self._chunk_ids = data["chunk_ids"]
        if (self.dir / "index.faiss").exists():
            # Ce fichier a été écrit par notre propre application : on peut
            # le relire sans risque (FAISS demande de le confirmer).
            self._index = FAISS.load_local(str(self.dir), self.embeddings, allow_dangerous_deserialization=True)

    def _save(self) -> None:
        if self._index is not None:
            self._index.save_local(str(self.dir))
        data = {
            "signature": self.signature,
            "documents": [asdict(d) for d in self._docs.values()],
            "chunk_ids": self._chunk_ids,
        }
        self._registry_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    # --- Opérations -------------------------------------------------------
    def all(self) -> list[DocumentInfo]:
        return sorted(self._docs.values(), key=lambda d: d.created_at, reverse=True)

    def get(self, doc_id: str) -> DocumentInfo | None:
        return self._docs.get(doc_id)

    def find_by_filename(self, filename: str) -> DocumentInfo | None:
        return next((d for d in self._docs.values() if d.filename == filename), None)

    @property
    def chunk_count(self) -> int:
        return sum(d.chunks for d in self._docs.values())

    def add(self, filename: str, pages: int, chunks: list[Document], origin: str) -> DocumentInfo:
        with self._lock:
            # Réservation du nom SOUS le verrou : deux imports simultanés du
            # même fichier ne peuvent pas passer tous les deux.
            if self.find_by_filename(filename) or filename in self._pending:
                raise DuplicateDocumentError(filename)
            self._pending.add(filename)
        try:
            doc_id = uuid.uuid4().hex[:12]
            ids = [f"{doc_id}:{i}" for i in range(len(chunks))]
            for chunk in chunks:
                chunk.metadata["doc_id"] = doc_id
            # Le calcul des embeddings (appel réseau, parfois long) se fait HORS
            # verrou : les autres utilisateurs peuvent continuer à poser des questions.
            vectors = self.embeddings.embed_documents([c.page_content for c in chunks])
            pairs = list(zip((c.page_content for c in chunks), vectors))
            metadatas = [c.metadata for c in chunks]
            with self._lock:
                if self._index is None:
                    self._index = FAISS.from_embeddings(pairs, self.embeddings, metadatas=metadatas, ids=ids)
                else:
                    self._index.add_embeddings(pairs, metadatas=metadatas, ids=ids)
                info = DocumentInfo(
                    id=doc_id,
                    filename=filename,
                    pages=pages,
                    chunks=len(chunks),
                    origin=origin,
                    created_at=datetime.now(timezone.utc).isoformat(),
                )
                self._docs[doc_id] = info
                self._chunk_ids[doc_id] = ids
                self._save()
            return info
        finally:
            with self._lock:
                self._pending.discard(filename)

    def delete(self, doc_id: str) -> bool:
        with self._lock:
            if doc_id not in self._docs:
                return False
            if self._index is not None:
                self._index.delete(self._chunk_ids[doc_id])
            del self._docs[doc_id]
            del self._chunk_ids[doc_id]
            if not self._docs:
                # Plus aucun document : on supprime l'index vide.
                self._index = None
                for name in ("index.faiss", "index.pkl"):
                    (self.dir / name).unlink(missing_ok=True)
            self._save()
        return True

    def search(self, query: str, k: int, doc_ids: list[str] | None = None) -> list[tuple[Document, float]]:
        """Renvoie les `k` morceaux les plus proches de la question.

        `doc_ids` permet de ne chercher que dans certains documents.
        Le score est une distance : plus il est petit, plus c'est proche.
        """
        if self._index is None:
            return []
        # Vectorisation de la question hors verrou (appel réseau avec Gemini).
        vector = self.embeddings.embed_query(query)
        with self._lock:  # pas de lecture pendant qu'un import modifie l'index
            if self._index is None:
                return []
            if not doc_ids:
                return self._index.similarity_search_with_score_by_vector(vector, k=k)
            wanted = set(doc_ids)
            # FAISS cherche d'abord les `fetch_k` voisins, PUIS applique le filtre.
            # Avec un petit fetch_k, un petit document sélectionné peut être
            # entièrement écarté par un gros PDF. On examine donc tout l'index.
            return self._index.similarity_search_with_score_by_vector(
                vector,
                k=k,
                filter=lambda md: md.get("doc_id") in wanted,
                fetch_k=self._index.index.ntotal,
            )
