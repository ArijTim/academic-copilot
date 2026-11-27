"""Choix des « fournisseurs » d'IA : Google Gemini (réel, offre gratuite) ou mode démo.

Le reste du code ne sait pas lequel est utilisé : il reçoit simplement un
objet `Embeddings` et un objet « modèle de chat ». C'est ce qui permet de
changer de fournisseur (ou de tester sans clé) en ne modifiant que ce fichier.
"""

import hashlib
import math
import re

from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel

from app.config import Settings

# Mots très fréquents qui ne disent rien du sujet : on les ignore en mode démo,
# sinon « quelles sont les conditions pour… » ressemblerait à n'importe quel texte.
STOPWORDS = set(
    "les des une un le la du de et en est sont pour par sur dans avec que qui quoi quel quelle quels quelles "
    "ce cette ces se sa son ses leur leurs au aux pas plus ou mais donc car ne ni il elle ils elles on nous vous "
    "je tu me te moi toi lui y a ont être avoir fait faire comme tout tous toute toutes peut entre après avant "
    "the and for are what how with this that from".split()
)


class HashingEmbeddings(Embeddings):
    """Embeddings de démonstration, calculés localement et gratuitement.

    Chaque mot est « haché » vers une case d'un vecteur de taille fixe ; on
    compte les mots puis on normalise. Ce n'est pas aussi intelligent que les
    embeddings de Gemini (pas de synonymes), mais des textes qui partagent des
    mots se retrouvent proches : la recherche fonctionne vraiment.
    """

    def __init__(self, size: int = 512):
        self.size = size

    def _embed(self, text: str) -> list[float]:
        vec = [0.0] * self.size
        for word in re.findall(r"\w{3,}", text.lower()):
            if word in STOPWORDS:
                continue
            h = int(hashlib.md5(word.encode()).hexdigest(), 16)
            vec[h % self.size] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


def _unit(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


class NormalizedEmbeddings(Embeddings):
    """Ramène chaque vecteur à une longueur de 1.

    Gemini ne normalise ses embeddings qu'en taille complète (3072). En taille
    réduite (768), il faut le faire nous-mêmes : sinon la distance utilisée par
    FAISS mesure aussi la « longueur » des vecteurs, et la recherche se dégrade.
    """

    def __init__(self, inner: Embeddings):
        self.inner = inner

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [_unit(v) for v in self.inner.embed_documents(texts)]

    def embed_query(self, text: str) -> list[float]:
        return _unit(self.inner.embed_query(text))


def get_embeddings(settings: Settings) -> Embeddings:
    if settings.demo_mode:
        return HashingEmbeddings()
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    return NormalizedEmbeddings(
        GoogleGenerativeAIEmbeddings(
            model=settings.embedding_model,
            google_api_key=settings.gemini_api_key,
            output_dimensionality=settings.embedding_dimensions,
        )
    )


def embeddings_signature(settings: Settings) -> str:
    """Identifie le modèle d'embeddings, pour ne pas mélanger deux index incompatibles."""
    if settings.demo_mode:
        return "demo-hashing-512"
    return f"gemini:{settings.embedding_model}:{settings.embedding_dimensions}"


def get_chat_model(settings: Settings) -> BaseChatModel | None:
    """Renvoie le modèle de chat Gemini, ou None en mode démo."""
    if settings.demo_mode:
        return None
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(
        model=settings.chat_model,
        temperature=settings.temperature,
        google_api_key=settings.gemini_api_key,
        # L'offre gratuite limite le nombre de requêtes par minute :
        # on réessaie automatiquement quelques fois avant d'abandonner.
        max_retries=3,
    )


def describe_provider_error(exc: Exception) -> str:
    """Traduit une erreur de l'API Gemini en message compréhensible.

    Le détail technique reste dans les logs du serveur : on n'envoie pas au
    navigateur le texte brut de l'erreur (il peut contenir des infos internes).
    """
    text = str(exc).lower()
    if "429" in text or "resource_exhausted" in text or "quota" in text:
        return "Quota gratuit Gemini atteint. Patientez une minute puis réessayez."
    if "api key" in text or "api_key" in text or "401" in text or "403" in text or "permission" in text:
        return "Clé Gemini refusée. Vérifiez GEMINI_API_KEY dans backend/.env."
    if "404" in text or "not found" in text:
        return "Modèle Gemini introuvable. Vérifiez CHAT_MODEL / EMBEDDING_MODEL dans backend/.env."
    return "Le service Gemini n'a pas pu répondre. Réessayez dans un instant."
