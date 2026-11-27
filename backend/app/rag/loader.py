"""Étape 1 du RAG : lire les fichiers puis les découper en morceaux (chunks).

Chaque morceau garde des *métadonnées* (nom du fichier, numéro de page) :
ce sont elles qui permettent d'afficher les références dans les réponses.
"""

import io
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}


class UnsupportedFileError(ValueError):
    """Le fichier n'est pas d'un type pris en charge, ou il est vide."""


def load_bytes(data: bytes, filename: str) -> list[Document]:
    """Transforme le contenu brut d'un fichier en une liste de pages."""
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        allowed = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise UnsupportedFileError(f"Type « {ext or '?'} » non pris en charge (autorisés : {allowed}).")

    if ext == ".pdf":
        try:
            reader = PdfReader(io.BytesIO(data))
            # Une Document par page : on garde le numéro de page (1, 2, 3…).
            pages = [
                Document(page_content=(page.extract_text() or ""), metadata={"source": filename, "page": i + 1})
                for i, page in enumerate(reader.pages)
            ]
        except Exception as exc:  # PDF corrompu, chiffré…
            raise UnsupportedFileError(f"Impossible de lire le PDF : {exc}") from exc
    else:
        text = data.decode("utf-8", errors="replace")
        pages = [Document(page_content=text, metadata={"source": filename, "page": None})]

    # On ignore les pages vides (ex. pages de garde ou PDF scannés sans texte).
    pages = [p for p in pages if p.page_content.strip()]
    if not pages:
        raise UnsupportedFileError(
            "Aucun texte trouvé dans ce fichier (s'agit-il d'un PDF scanné ? il faudrait de l'OCR)."
        )
    return pages


def load_path(path: Path) -> list[Document]:
    return load_bytes(path.read_bytes(), path.name)


def split_documents(pages: list[Document], chunk_size: int, chunk_overlap: int) -> list[Document]:
    """Découpe les pages en morceaux d'environ `chunk_size` caractères.

    Le découpeur « récursif » essaie d'abord de couper entre deux paragraphes,
    puis entre deux lignes, puis entre deux mots : les idées restent entières.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(pages)
    for i, chunk in enumerate(chunks):
        chunk.metadata["chunk"] = i
    return chunks
