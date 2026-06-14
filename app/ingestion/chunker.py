from langchain_core.documents import Document
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

from app.config import get_settings

MARKDOWN_HEADERS = [
    ("#", "header_1"),
    ("##", "header_2"),
    ("###", "header_3"),
]


def split_documents(documents: list[Document]) -> list[Document]:
    settings = get_settings()
    header_splitter = MarkdownHeaderTextSplitter(headers_to_split_on=MARKDOWN_HEADERS)
    recursive_splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n## ", "\n### ", "\n```", "\n\n", "\n", " ", ""],
    )

    chunks: list[Document] = []
    for document in documents:
        header_chunks = header_splitter.split_text(document.page_content)
        if not header_chunks:
            header_chunks = [document]

        for header_chunk in header_chunks:
            metadata = {**document.metadata, **header_chunk.metadata}
            sub_chunks = recursive_splitter.split_documents(
                [
                    Document(
                        page_content=header_chunk.page_content,
                        metadata=metadata,
                    )
                ]
            )
            chunks.extend(sub_chunks)

    for index, chunk in enumerate(chunks):
        chunk.metadata["chunk_index"] = index
    return chunks
