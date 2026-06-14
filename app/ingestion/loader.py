from pathlib import Path

import httpx
from bs4 import BeautifulSoup
from langchain_core.documents import Document

SUPPORTED_EXTENSIONS = {".md", ".txt", ".html", ".htm"}


def load_file(path: Path) -> Document:
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {suffix}")

    raw = path.read_text(encoding="utf-8", errors="ignore")
    if suffix in {".html", ".htm"}:
        text = html_to_text(raw)
    else:
        text = raw.strip()

    title = extract_title(text, path.stem)
    return Document(
        page_content=text,
        metadata={
            "source": path.name,
            "title": title,
            "origin": str(path),
        },
    )


def load_directory(directory: Path) -> list[Document]:
    documents: list[Document] = []
    if not directory.exists():
        return documents

    for path in sorted(directory.rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
            documents.append(load_file(path))
    return documents


def load_url(url: str, timeout: float = 30.0) -> Document:
    response = httpx.get(url, timeout=timeout, follow_redirects=True)
    response.raise_for_status()
    content_type = response.headers.get("content-type", "")

    if "html" in content_type or url.endswith((".html", ".htm")):
        text = html_to_text(response.text)
    else:
        text = response.text.strip()

    source = url.split("/")[-1] or "web_document"
    if not source.endswith((".md", ".txt", ".html")):
        source = f"{source}.html"

    title = extract_title(text, source)
    return Document(
        page_content=text,
        metadata={
            "source": source,
            "title": title,
            "origin": url,
        },
    )


def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    main = soup.find("main") or soup.find("article") or soup.body
    text = main.get_text("\n", strip=True) if main else soup.get_text("\n", strip=True)
    return "\n".join(line for line in text.splitlines() if line.strip())


def extract_title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
        if stripped:
            break
    return fallback.replace("_", " ").replace("-", " ").title()
