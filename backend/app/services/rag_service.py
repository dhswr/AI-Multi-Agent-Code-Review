import logging
from typing import Protocol

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings

logger = logging.getLogger(__name__)


class VectorStore(Protocol):
    async def add_documents(self, collection: str, docs: list[dict]) -> list[str]: ...
    async def query(self, collection: str, query_text: str, top_k: int, filters: dict | None = None) -> list[dict]: ...
    async def delete_collection(self, collection: str) -> None: ...


class ChromaVectorStore:
    def __init__(self, persist_dir: str = ""):
        dir_path = persist_dir or settings.chroma_persist_dir
        self.client = chromadb.PersistentClient(
            path=dir_path,
            settings=ChromaSettings(anonymized_telemetry=False),
        )

    async def add_documents(self, collection: str, docs: list[dict]) -> list[str]:
        col = self.client.get_or_create_collection(name=collection)
        ids = [f"{collection}_{i}" for i in range(len(docs))]
        documents = [d["content"] for d in docs]
        metadatas = [d.get("metadata", {}) for d in docs]

        col.add(ids=ids, documents=documents, metadatas=metadatas)
        return ids

    async def query(self, collection: str, query_text: str, top_k: int = 5, filters: dict | None = None) -> list[dict]:
        try:
            col = self.client.get_collection(name=collection)
        except Exception:
            return []

        where = filters if filters else None
        results = col.query(query_texts=[query_text], n_results=top_k, where=where)

        docs = []
        for i in range(len(results["ids"][0])):
            docs.append({
                "id": results["ids"][0][i],
                "content": results["documents"][0][i],
                "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                "distance": results["distances"][0][i] if results["distances"] else 0,
            })
        return docs

    async def delete_collection(self, collection: str) -> None:
        try:
            self.client.delete_collection(name=collection)
        except Exception:
            pass


class RAGService:
    def __init__(self, vector_store: VectorStore):
        self.store = vector_store

    async def index_project_code(self, project_id: str, files: list[dict]) -> None:
        """Index project source files for architecture pattern retrieval."""
        collection = f"project_{project_id}"
        chunks = []

        for file_info in files:
            content = file_info.get("content", "")
            if not content:
                continue

            chunk_size = 2000
            for i in range(0, len(content), chunk_size):
                chunk = content[i : i + chunk_size]
                if chunk.strip():
                    chunks.append({
                        "content": chunk,
                        "metadata": {
                            "source_file": file_info.get("path", ""),
                            "chunk_index": i // chunk_size,
                            "language": file_info.get("language", ""),
                            "pattern_type": _detect_pattern_type(content),
                        },
                    })

        await self.store.add_documents(collection, chunks)
        logger.info(f"Indexed {len(chunks)} chunks for project {project_id}")

    async def retrieve_patterns(self, project_id: str, query: str, top_k: int = 5) -> list[dict]:
        """Retrieve relevant architecture patterns for a code change."""
        collection = f"project_{project_id}"
        return await self.store.query(collection, query, top_k=top_k)

    async def reindex_project(self, project_id: str, files: list[dict]) -> None:
        collection = f"project_{project_id}"
        await self.store.delete_collection(collection)
        await self.index_project_code(project_id, files)


def _detect_pattern_type(code: str) -> str:
    """Heuristically detect what architectural pattern a code chunk represents."""
    code_lower = code.lower()
    if any(kw in code_lower for kw in ["@controller", "router", "@get", "@post", "@app."]):
        return "routing"
    elif any(kw in code_lower for kw in ["class.*service", "class.*usecase", "@injectable"]):
        return "service_layer"
    elif any(kw in code_lower for kw in ["class.*repository", "class.*dao", ".query", "session."]):
        return "data_access"
    elif any(kw in code_lower for kw in ["class.*model", "@entity", "__tablename__"]):
        return "model"
    elif any(kw in code_lower for kw in ["raise", "except", "error", "try", "catch"]):
        return "error_handling"
    elif any(kw in code_lower for kw in ["log", "logger", "logging"]):
        return "logging"
    elif any(kw in code_lower for kw in ["class.*factory", "class.*builder"]):
        return "creational_pattern"
    else:
        return "general"
