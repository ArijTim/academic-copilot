"""Configuration commune des tests.

Tous les tests tournent en mode démo : pas de clé, pas de réseau, pas de frais.
Chaque test reçoit un dossier de stockage temporaire tout neuf.
"""

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def sample_dir(tmp_path):
    d = tmp_path / "sample"
    d.mkdir()
    (d / "regles.md").write_text(
        "# Rattrapage\n\nLa session de rattrapage a lieu en juin. "
        "On ne repasse que les UE dont la note est inférieure à 10/20.",
        encoding="utf-8",
    )
    return d


@pytest.fixture
def settings(tmp_path, sample_dir):
    return Settings(
        _env_file=None,  # ignore un éventuel .env local avec une vraie clé
        gemini_api_key="",
        storage_dir=tmp_path / "storage",
        sample_dir=sample_dir,
        chunk_size=200,
        chunk_overlap=20,
    )


@pytest.fixture
def client(settings):
    # Le « with » déclenche le démarrage (lifespan) : index + documents d'exemple.
    with TestClient(create_app(settings)) as c:
        yield c


def make_pdf(text: str) -> bytes:
    """Fabrique un petit PDF valide d'une page contenant `text`."""
    content = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return bytes(out)
