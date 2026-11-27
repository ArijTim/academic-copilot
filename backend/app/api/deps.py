"""Dépendances partagées par les routes.

Les objets « lourds » (index, pipeline) sont créés une seule fois au
démarrage et rangés dans `app.state`. Les routes les récupèrent ici.
On y trouve aussi les deux protections de l'API : le code admin et la
limite de questions par minute.
"""

import secrets
import threading
import time
from collections import defaultdict, deque

from fastapi import Depends, Header, HTTPException, Request, status

from app.config import Settings
from app.rag.pipeline import RAGPipeline
from app.rag.vectorstore import DocumentStore


def get_store(request: Request) -> DocumentStore:
    return request.app.state.store


def get_pipeline(request: Request) -> RAGPipeline:
    return request.app.state.pipeline


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def require_admin(
    settings: Settings = Depends(get_app_settings),
    x_admin_token: str | None = Header(default=None),
) -> None:
    """Protège l'import et la suppression quand ADMIN_TOKEN est défini."""
    expected = settings.admin_token.strip()
    if not expected:
        return  # pas de code configuré (usage local) : accès libre
    # compare_digest : comparaison en temps constant (évite de deviner le code
    # en mesurant le temps de réponse).
    if not x_admin_token or not secrets.compare_digest(x_admin_token.encode(), expected.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Code administrateur requis pour modifier la bibliothèque.")


class RateLimiter:
    """Limite simple « N requêtes par fenêtre de temps » par adresse IP, en mémoire."""

    def __init__(self, limit: int, window: float = 60.0):
        self.limit = limit
        self.window = window
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> float | None:
        """Renvoie None si la requête est acceptée, sinon le nombre de secondes à attendre."""
        if self.limit <= 0:
            return None
        now = time.monotonic()
        with self._lock:
            if len(self._hits) > 10_000:
                # Ménage : on oublie les adresses inactives (évite une fuite de mémoire).
                for k in [k for k, h in self._hits.items() if not h or now - h[-1] > self.window]:
                    del self._hits[k]
            hits = self._hits[key]
            while hits and now - hits[0] > self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                return self.window - (now - hits[0])
            hits.append(now)
            return None


def client_ip(request: Request) -> str:
    # Derrière Render, la vraie adresse du visiteur est dans X-Forwarded-For.
    # On prend la DERNIÈRE valeur, ajoutée par le proxy de Render : les
    # premières sont écrites par le visiteur lui-même et peuvent être inventées
    # (sinon il suffirait de changer d'en-tête pour contourner la limite).
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "inconnu"


def limit_chat(request: Request) -> None:
    retry = request.app.state.chat_limiter.check(client_ip(request))
    if retry is not None:
        wait = int(retry) + 1
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"Trop de questions d'affilée. Réessayez dans {wait} s.",
            headers={"Retry-After": str(wait)},
        )
