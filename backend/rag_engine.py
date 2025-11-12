from typing import List, Dict, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from openai import OpenAI
import uuid
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RAGEngine:
    """
    Retrieval-Augmented Generation Engine
    Handles document embedding, retrieval, and LLM-based response generation
    """

    def __init__(
        self,
        qdrant_host: str,
        qdrant_port: int,
        openai_api_key: str,
        collection_name: str,
        embedding_model: str = "text-embedding-3-small",
        llm_model: str = "gpt-4o-mini"
    ):
        self.qdrant_client = QdrantClient(host=qdrant_host, port=qdrant_port)
        self.openai_client = OpenAI(api_key=openai_api_key)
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
                self.qdrant_client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(size=1536, distance=Distance.COSINE)
                )
                logger.info(f"Collection {self.collection_name} created successfully")
        except Exception as e:
            logger.error(f"Error ensuring collection exists: {e}")
            raise

    def get_embedding(self, text: str) -> List[float]:
        """Generate embeddings for text using OpenAI"""
        try:
            response = self.openai_client.embeddings.create(
                model=self.embedding_model,
                input=text
            )
            return response.data[0].embedding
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
        """
        Query using RAG: Retrieve relevant documents and generate response
        """
        # Generate conversation ID if not provided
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

        # Build messages for LLM
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(history[-6:])  # Last 3 exchanges
        messages.append({"role": "user", "content": query})

        # Generate response
        try:
            response = self.openai_client.chat.completions.create(
                model=self.llm_model,
                messages=messages,
                temperature=0.7,
                max_tokens=1000
            )

            assistant_message = response.choices[0].message.content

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

        messages = [
            {
                "role": "system",
                "content": "You are a helpful AI assistant. Provide accurate and helpful responses."
            }
        ]
        messages.extend(history[-6:])
        messages.append({"role": "user", "content": query})

        try:
            response = self.openai_client.chat.completions.create(
                model=self.llm_model,
                messages=messages,
                temperature=0.7,
                max_tokens=1000
            )

            assistant_message = response.choices[0].message.content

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

            return {
                "status": "healthy",
                "qdrant_connected": True,
                "collection_exists": collection_exists,
                "document_count": document_count
            }
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "unhealthy",
                "qdrant_connected": False,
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
