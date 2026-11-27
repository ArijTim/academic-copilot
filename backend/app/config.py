"""Réglages de l'application.

Tous les réglages viennent de variables d'environnement (ou du fichier `.env`).
Pydantic-settings les lit, les convertit au bon type et les valide.
Ainsi, aucun secret (comme la clé Gemini) n'est écrit dans le code.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Dossier `backend/` : sert de base pour tous les chemins relatifs.
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Google Gemini (offre gratuite) -----------------------------------
    # Clé gratuite sur https://aistudio.google.com/apikey
    # Laisser vide = mode démo (aucun appel, réponses simulées).
    # On accepte GEMINI_API_KEY ou GOOGLE_API_KEY (nom utilisé par Google).
    gemini_api_key: str = Field(default="", validation_alias=AliasChoices("gemini_api_key", "google_api_key"))
    chat_model: str = "gemini-3.5-flash"
    embedding_model: str = "gemini-embedding-001"
    embedding_dimensions: int = 768  # vecteurs plus petits = index plus léger
    temperature: float = 0.2

    # --- RAG --------------------------------------------------------------
    chunk_size: int = 1000  # taille d'un morceau, en caractères
    chunk_overlap: int = 150  # chevauchement entre deux morceaux
    top_k: int = 4  # nombre de passages envoyés au modèle

    # --- Stockage ---------------------------------------------------------
    storage_dir: Path = BASE_DIR / "storage"  # index FAISS + registre
    sample_dir: Path = BASE_DIR / "data" / "sample"  # indexés au démarrage
    max_upload_mb: int = 20

    # --- Web --------------------------------------------------------------
    # Adresses autorisées à appeler l'API depuis un navigateur, séparées par
    # des virgules. Exemple : "http://localhost:5173,https://mon-app.vercel.app"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # --- Sécurité ---------------------------------------------------------
    # Si renseigné, importer ou supprimer un document exige ce code
    # (en-tête « X-Admin-Token »). Indispensable une fois l'app en ligne.
    admin_token: str = ""
    # Nombre maximal de questions par minute et par adresse IP (0 = illimité).
    chat_rate_limit: int = 15

    @property
    def demo_mode(self) -> bool:
        """Vrai quand aucune clé Gemini n'est configurée."""
        return not self.gemini_api_key.strip()

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    """Renvoie une seule instance partagée (lue une fois au démarrage)."""
    return Settings()
