from typing import Any, Dict, List, Optional

from loguru import logger

from agentchat.settings import app_settings


class SearchModel:
    def __init__(
        self,
        content: str,
        chunk_id: str,
        file_id: str,
        file_name: str,
        knowledge_id: str,
        update_time: str,
        summary: str,
        score: float,
    ):
        self.content = content
        self.chunk_id = chunk_id
        self.file_id = file_id
        self.file_name = file_name
        self.knowledge_id = knowledge_id
        self.update_time = update_time
        self.summary = summary
        self.score = score


class ChromaClient:
    def __init__(self, path: str = "rag_chroma_db"):
        import chromadb

        self.collections: Dict[str, Any] = {}
        self.client = chromadb.PersistentClient(path=path)

    def _get_collection(self, collection_name: str):
        if collection_name not in self.collections:
            self.collections[collection_name] = self.client.get_or_create_collection(
                name=collection_name,
                metadata={"hnsw:space": "l2"},
            )
        return self.collections[collection_name]

    @staticmethod
    def _clean_metadata(metadata: Dict[str, Any]) -> Dict[str, Any]:
        return {key: "" if value is None else value for key, value in metadata.items()}

    @staticmethod
    def _search_results_to_documents(results: Dict[str, Any]) -> List[SearchModel]:
        documents = []
        ids = results.get("ids", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        contents = results.get("documents", [[]])[0]
        distances = results.get("distances", [[]])[0]

        for index, _ in enumerate(ids):
            metadata = metadatas[index] or {}
            distance = distances[index] if index < len(distances) else 0
            documents.append(
                SearchModel(
                    content=contents[index] if index < len(contents) else "",
                    chunk_id=metadata.get("chunk_id", ""),
                    file_id=metadata.get("file_id", ""),
                    file_name=metadata.get("file_name", ""),
                    knowledge_id=metadata.get("knowledge_id", ""),
                    update_time=metadata.get("update_time", ""),
                    summary=metadata.get("summary", ""),
                    score=distance,
                )
            )
        return documents

    async def insert(self, collection_name: str, chunks) -> bool:
        from agentchat.services.rag.embedding import get_embedding

        collection = self._get_collection(collection_name)
        ids = []
        documents = []
        metadatas = []

        for chunk in chunks:
            ids.append(chunk.chunk_id)
            documents.append(chunk.content)
            metadatas.append(
                self._clean_metadata(
                    {
                        "chunk_id": chunk.chunk_id,
                        "file_id": chunk.file_id,
                        "file_name": chunk.file_name,
                        "knowledge_id": chunk.knowledge_id,
                        "update_time": str(chunk.update_time),
                        "summary": chunk.summary,
                        "is_summary": False,
                    }
                )
            )

            if chunk.summary:
                ids.append(f"{chunk.chunk_id}_summary")
                documents.append(chunk.summary)
                metadatas.append(
                    self._clean_metadata(
                        {
                            "chunk_id": chunk.chunk_id,
                            "file_id": chunk.file_id,
                            "file_name": chunk.file_name,
                            "knowledge_id": chunk.knowledge_id,
                            "update_time": str(chunk.update_time),
                            "summary": chunk.summary,
                            "is_summary": True,
                        }
                    )
                )

        embeddings = await get_embedding(documents)
        collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        logger.info(f"Inserted {len(chunks)} chunks into Chroma collection '{collection_name}'")
        return True

    async def search(self, query: str, collection_name: str, top_k: int = 10) -> List[SearchModel]:
        from agentchat.services.rag.embedding import get_embedding

        collection = self._get_collection(collection_name)
        query_embedding = await get_embedding(query)
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["metadatas", "documents", "distances"],
            where={"is_summary": False},
        )
        return self._search_results_to_documents(results)

    async def search_summary(self, query: str, collection_name: str, top_k: int = 10) -> List[SearchModel]:
        from agentchat.services.rag.embedding import get_embedding

        collection = self._get_collection(collection_name)
        query_embedding = await get_embedding(query)
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["metadatas", "documents", "distances"],
            where={"is_summary": True},
        )
        return self._search_results_to_documents(results)

    async def delete_by_file_id(self, file_id: str, collection_name: str) -> bool:
        collection = self._get_collection(collection_name)
        collection.delete(where={"file_id": file_id})
        logger.info(f"Deleted Chroma documents for file_id '{file_id}'")
        return True


class VectorClientProxy:
    def __init__(self):
        self._client: Optional[ChromaClient] = None

    def _get_client(self) -> ChromaClient:
        if self._client is None:
            vector_db = app_settings.rag.vector_db if app_settings.rag else {}
            mode = vector_db.get("mode", "chroma")
            if mode != "chroma":
                raise NotImplementedError(f"RAG vector_db mode '{mode}' is not implemented")
            self._client = ChromaClient(path=vector_db.get("path", "rag_chroma_db"))
        return self._client

    async def insert(self, collection_name: str, chunks) -> bool:
        return await self._get_client().insert(collection_name, chunks)

    async def search(self, query: str, collection_name: str, top_k: int = 10) -> List[SearchModel]:
        return await self._get_client().search(query, collection_name, top_k)

    async def search_summary(self, query: str, collection_name: str, top_k: int = 10) -> List[SearchModel]:
        return await self._get_client().search_summary(query, collection_name, top_k)

    async def delete_by_file_id(self, file_id: str, collection_name: str) -> bool:
        return await self._get_client().delete_by_file_id(file_id, collection_name)


milvus_client = VectorClientProxy()
