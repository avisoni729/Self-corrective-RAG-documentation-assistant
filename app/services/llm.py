import ssl

import certifi
from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import get_settings


def _bootstrap_ssl() -> None:
    import os

    settings = get_settings()
    if not settings.ssl_verify:
        return

    cafile = certifi.where()
    os.environ.setdefault("SSL_CERT_FILE", cafile)
    os.environ.setdefault("REQUESTS_CA_BUNDLE", cafile)
    ssl._create_default_https_context = lambda: ssl.create_default_context(cafile=cafile)


def _unverified_ssl_context() -> ssl.SSLContext:
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    return context


def get_llm(temperature: float = 0.0) -> ChatGoogleGenerativeAI:
    _bootstrap_ssl()
    settings = get_settings()
    if not settings.google_api_key or settings.google_api_key == "your_key_here":
        raise ValueError("GOOGLE_API_KEY is not set. Copy .env.example to .env and add your key.")

    kwargs = {
        "model": settings.gemini_model,
        "google_api_key": settings.google_api_key,
        "temperature": temperature,
    }

    if not settings.ssl_verify:
        context = _unverified_ssl_context()
        kwargs["client_args"] = {"verify": context}

    return ChatGoogleGenerativeAI(**kwargs)
