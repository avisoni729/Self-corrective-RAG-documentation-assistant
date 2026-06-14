from functools import lru_cache
import hashlib
import logging
import math
import re
from typing import Literal

from langchain_core.embeddings import Embeddings

from app.config import get_settings

logger = logging.getLogger(__name__)

EMBEDDING_DIM = 384
EmbeddingBackend = Literal["google", "offline", "onnx", "auto"]


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9_]+", text.lower())


def _hash_embed(text: str) -> list[float]:
    vec = [0.0] * EMBEDDING_DIM
    tokens = _tokenize(text)
    if not tokens:
        return vec

    for token in tokens:
        digest = hashlib.sha256(token.encode()).digest()
        for index in range(0, min(len(digest), 16), 2):
            bucket = int.from_bytes(digest[index : index + 2], "little") % EMBEDDING_DIM
            vec[bucket] += 1.0

    norm = math.sqrt(sum(value * value for value in vec))
    if norm > 0:
        vec = [value / norm for value in vec]
    return vec


class OfflineHashEmbeddings(Embeddings):
    """Deterministic local embeddings — no network or model download required."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [_hash_embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return _hash_embed(text)


class ChromaDefaultEmbeddings(Embeddings):
    """Chroma's bundled ONNX MiniLM model (requires a one-time model download)."""

    def __init__(self) -> None:
        from chromadb.utils import embedding_functions

        self._ef = embedding_functions.DefaultEmbeddingFunction()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._ef(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._ef([text])[0]


def _bootstrap_ssl() -> None:
    try:
        import os
        import ssl

        import certifi

        cafile = certifi.where()
        os.environ["SSL_CERT_FILE"] = cafile
        os.environ["REQUESTS_CA_BUNDLE"] = cafile
        ssl._create_default_https_context = lambda: ssl.create_default_context(cafile=cafile)
    except Exception:
        pass


def _google_ssl_context():
    import ssl

    settings = get_settings()
    if settings.ssl_verify:
        return None
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    return context


def _create_google_embeddings() -> Embeddings:
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    settings = get_settings()
    if not settings.google_api_key or settings.google_api_key == "your_key_here":
        raise ValueError("GOOGLE_API_KEY is not set. Copy .env.example to .env and add your key.")

    _bootstrap_ssl()
    kwargs = {
        "model": settings.google_embedding_model,
        "google_api_key": settings.google_api_key,
    }
    context = _google_ssl_context()
    if context is not None:
        kwargs["client_args"] = {"verify": context}

    logger.info("Using Google API embeddings (%s)", settings.google_embedding_model)
    return GoogleGenerativeAIEmbeddings(**kwargs)


def _create_embeddings() -> Embeddings:
    settings = get_settings()
    backend = settings.embedding_backend

    if backend == "google":
        return _create_google_embeddings()

    if backend == "offline":
        logger.info("Using offline hash embeddings (antivirus/network safe mode)")
        return OfflineHashEmbeddings()

    if backend == "onnx":
        _bootstrap_ssl()
        logger.info("Loading Chroma ONNX embeddings")
        return ChromaDefaultEmbeddings()

    _bootstrap_ssl()
    try:
        embeddings = ChromaDefaultEmbeddings()
        embeddings.embed_query("connectivity test")
        logger.info("Using Chroma ONNX embeddings")
        return embeddings
    except Exception as exc:
        logger.warning(
            "Could not load Chroma ONNX embeddings (%s). Falling back to offline hash embeddings.",
            exc,
        )
        return OfflineHashEmbeddings()


@lru_cache
def get_embeddings() -> Embeddings:
    return _create_embeddings()
