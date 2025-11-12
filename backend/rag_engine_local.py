from typing import List, Dict, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams
import requests
import uuid
import logging
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RAGEngineLocal:
    """
    Retrieval-Augmented Generation Engine with Local LLM (Ollama)
    """

    def __init__(
        self,
        qdrant_host: str,
        qdrant_port: int,
        ollama_host: str,
        collection_name: str,
        embedding_model: str = "nomic-embed-text:latest",
        llm_model: str = "llama3.2:latest"
    ):
        self.qdrant_client = QdrantClient(host=qdrant_host, port=qdrant_port)
        self.ollama_host = ollama_host
        self.collection_name = collection_name
        self.embedding_model = embedding_model
        self.llm_model = llm_model
        self.conversation_history: Dict[str, List[Dict]] = {}

        # Initialize collection if it doesn't exist
        self._ensure_collection_exists()

    def _ensure_collection_exists(self):
        """Create collection if it doesn't exist"""
        try:
            collections = self.qdrant_client.get_collections().collections
            collection_names = [c.name for c in collections]

            if self.collection_name not in collection_names:
                logger.info(f"Creating collection: {self.collection_name}")
                # nomic-embed-text has 768 dimensions
                self.qdrant_client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(size=768, distance=Distance.COSINE)
                )
                logger.info(f"Collection {self.collection_name} created successfully")
        except Exception as e:
            logger.error(f"Error ensuring collection exists: {e}")
            raise

    def get_embedding(self, text: str) -> List[float]:
        """Generate embeddings using Ollama"""
        try:
            response = requests.post(
                f"{self.ollama_host}/api/embeddings",
                json={
                    "model": self.embedding_model,
                    "prompt": text
                }
            )
            response.raise_for_status()
            return response.json()["embedding"]
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise

    def search_similar_documents(
        self,
        query: str,
        limit: int = 5,
        score_threshold: float = 0.7
    ) -> List[Dict]:
        """Search for similar documents in the vector database"""
        try:
            query_vector = self.get_embedding(query)

            search_results = self.qdrant_client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=limit,
                score_threshold=score_threshold
            )

            results = []
            for result in search_results:
                results.append({
                    "id": result.id,
                    "score": result.score,
                    "content": result.payload.get("content", ""),
                    "metadata": result.payload.get("metadata", {})
                })

            return results
        except Exception as e:
            logger.error(f"Error searching documents: {e}")
            return []

    def query_with_rag(
        self,
        query: str,
        conversation_id: Optional[str] = None
    ) -> Dict:
        """Query using RAG with local LLM"""
        if not conversation_id:
            conversation_id = str(uuid.uuid4())

        # Search for relevant documents
        relevant_docs = self.search_similar_documents(query)

        # Build context from retrieved documents
        context = self._build_context(relevant_docs)

        # Get conversation history
        history = self.conversation_history.get(conversation_id, [])

        # Build system prompt
        system_prompt = self._build_system_prompt(context)

        # Build full prompt for Ollama
        full_prompt = self._build_ollama_prompt(system_prompt, history, query)

        # Generate response
        try:
            response = requests.post(
                f"{self.ollama_host}/api/generate",
                json={
                    "model": self.llm_model,
                    "prompt": full_prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "num_predict": 1000
                    }
                }
            )
            response.raise_for_status()
            assistant_message = response.json()["response"]

            # Update conversation history
            if conversation_id not in self.conversation_history:
                self.conversation_history[conversation_id] = []

            self.conversation_history[conversation_id].append({
                "role": "user",
                "content": query
            })
            self.conversation_history[conversation_id].append({
                "role": "assistant",
                "content": assistant_message
            })

            # Prepare sources
            sources = [
                {
                    "content": doc["content"][:200] + "...",
                    "score": doc["score"],
                    "metadata": doc["metadata"]
                }
                for doc in relevant_docs
            ]

            return {
                "response": assistant_message,
                "conversation_id": conversation_id,
                "sources": sources
            }

        except Exception as e:
            logger.error(f"Error generating response: {e}")
            raise

    def query_without_rag(
        self,
        query: str,
        conversation_id: Optional[str] = None
    ) -> Dict:
        """Query without RAG - direct LLM response"""
        if not conversation_id:
            conversation_id = str(uuid.uuid4())

        history = self.conversation_history.get(conversation_id, [])

        system_prompt = "You are a helpful AI assistant. Provide accurate and helpful responses."
        full_prompt = self._build_ollama_prompt(system_prompt, history, query)

        try:
            response = requests.post(
                f"{self.ollama_host}/api/generate",
                json={
                    "model": self.llm_model,
                    "prompt": full_prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "num_predict": 1000
                    }
                }
            )
            response.raise_for_status()
            assistant_message = response.json()["response"]

            # Update conversation history
            if conversation_id not in self.conversation_history:
                self.conversation_history[conversation_id] = []

            self.conversation_history[conversation_id].append({
                "role": "user",
                "content": query
            })
            self.conversation_history[conversation_id].append({
                "role": "assistant",
                "content": assistant_message
            })

            return {
                "response": assistant_message,
                "conversation_id": conversation_id,
                "sources": []
            }

        except Exception as e:
            logger.error(f"Error generating response: {e}")
            raise

    def _build_ollama_prompt(self, system_prompt: str, history: List[Dict], query: str) -> str:
        """Build prompt for Ollama"""
        prompt_parts = [f"System: {system_prompt}\n"]

        # Add conversation history
        for msg in history[-6:]:  # Last 3 exchanges
            role = "User" if msg["role"] == "user" else "Assistant"
            prompt_parts.append(f"{role}: {msg['content']}\n")

        # Add current query
        prompt_parts.append(f"User: {query}\nAssistant:")

        return "\n".join(prompt_parts)

    def _build_context(self, documents: List[Dict]) -> str:
        """Build context string from retrieved documents"""
        if not documents:
            return "No relevant documents found."

        context_parts = []
        for i, doc in enumerate(documents, 1):
            context_parts.append(f"Document {i} (relevance: {doc['score']:.2f}):\n{doc['content']}\n")

        return "\n".join(context_parts)

    def _build_system_prompt(self, context: str) -> str:
        """Build system prompt with context"""
        return f"""You are a helpful AI assistant with access to a knowledge base.
Use the following context to answer the user's question. If the context doesn't contain
relevant information, you can use your general knowledge but mention that the information
is not from the knowledge base.

Context from knowledge base:
{context}

Instructions:
- Provide accurate and helpful responses
- Cite information from the context when relevant
- Be clear when you're using general knowledge vs. the knowledge base
- If you're unsure, say so rather than making up information
"""

    def health_check(self) -> Dict:
        """Check the health of the RAG engine"""
        try:
            collections = self.qdrant_client.get_collections().collections
            collection_names = [c.name for c in collections]
            collection_exists = self.collection_name in collection_names

            document_count = 0
            if collection_exists:
                collection_info = self.qdrant_client.get_collection(self.collection_name)
                document_count = collection_info.points_count

            # Check Ollama connection
            try:
                ollama_response = requests.get(f"{self.ollama_host}/api/tags")
                ollama_connected = ollama_response.status_code == 200
            except:
                ollama_connected = False

            return {
                "status": "healthy" if ollama_connected else "degraded",
                "qdrant_connected": True,
                "ollama_connected": ollama_connected,
                "collection_exists": collection_exists,
                "document_count": document_count
            }
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "unhealthy",
                "qdrant_connected": False,
                "ollama_connected": False,
                "collection_exists": False,
                "document_count": 0
            }

    def list_collections(self) -> List[str]:
        """List all collections"""
        collections = self.qdrant_client.get_collections().collections
        return [c.name for c in collections]

    def clear_conversation(self, conversation_id: str):
        """Clear conversation history"""
        if conversation_id in self.conversation_history:
            del self.conversation_history[conversation_id]

    def get_collection_stats(self) -> Dict:
        """Get statistics about the collection"""
        try:
            collection_info = self.qdrant_client.get_collection(self.collection_name)
            return {
                "collection_name": self.collection_name,
                "points_count": collection_info.points_count,
                "status": collection_info.status,
                "vectors_count": collection_info.vectors_count
            }
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {}
