import os
import uuid
from typing import List, Dict
from pathlib import Path
import logging
import requests
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, Distance, VectorParams
import pypdf
from docx import Document

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DocumentProcessorLocal:
    """
    Process and ingest documents into the vector database using local Ollama embeddings
    """

    def __init__(
        self,
        qdrant_host: str,
        qdrant_port: int,
        ollama_host: str,
        collection_name: str,
        embedding_model: str = "nomic-embed-text:latest"
    ):
        self.qdrant_client = QdrantClient(host=qdrant_host, port=qdrant_port)
        self.ollama_host = ollama_host
        self.collection_name = collection_name
        self.embedding_model = embedding_model

        # Ensure collection exists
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

    def extract_text_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF file"""
        try:
            text = ""
            with open(file_path, 'rb') as file:
                pdf_reader = pypdf.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n"
            return text.strip()
        except Exception as e:
            logger.error(f"Error extracting text from PDF {file_path}: {e}")
            return ""

    def extract_text_from_docx(self, file_path: str) -> str:
        """Extract text from DOCX file"""
        try:
            doc = Document(file_path)
            text = "\n".join([para.text for para in doc.paragraphs])
            return text.strip()
        except Exception as e:
            logger.error(f"Error extracting text from DOCX {file_path}: {e}")
            return ""

    def extract_text_from_txt(self, file_path: str) -> str:
        """Extract text from TXT file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read().strip()
        except Exception as e:
            logger.error(f"Error reading TXT file {file_path}: {e}")
            return ""

    def extract_text(self, file_path: str) -> str:
        """Extract text based on file extension"""
        ext = Path(file_path).suffix.lower()

        if ext == '.pdf':
            return self.extract_text_from_pdf(file_path)
        elif ext == '.docx':
            return self.extract_text_from_docx(file_path)
        elif ext in ['.txt', '.md']:
            return self.extract_text_from_txt(file_path)
        else:
            logger.warning(f"Unsupported file type: {ext}")
            return ""

    def chunk_text(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """
        Split text into chunks with overlap
        """
        if not text:
            return []

        chunks = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = start + chunk_size

            # If this is not the last chunk, try to break at a sentence or paragraph
            if end < text_length:
                # Look for paragraph break
                last_para = text[start:end].rfind('\n\n')
                if last_para > chunk_size * 0.5:  # At least 50% of chunk size
                    end = start + last_para
                else:
                    # Look for sentence break
                    last_period = text[start:end].rfind('. ')
                    if last_period > chunk_size * 0.5:
                        end = start + last_period + 1

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            start = end - overlap if end < text_length else text_length

        return chunks

    def process_document(self, file_path: str) -> int:
        """
        Process a document: extract text, chunk, embed, and store
        Returns the number of chunks created
        """
        logger.info(f"Processing document: {file_path}")

        # Extract text
        text = self.extract_text(file_path)
        if not text:
            logger.warning(f"No text extracted from {file_path}")
            return 0

        # Chunk text
        chunks = self.chunk_text(text)
        logger.info(f"Created {len(chunks)} chunks from {file_path}")

        # Create points for Qdrant
        points = []
        for i, chunk in enumerate(chunks):
            try:
                # Generate embedding
                embedding = self.get_embedding(chunk)

                # Create point
                point = PointStruct(
                    id=str(uuid.uuid4()),
                    vector=embedding,
                    payload={
                        "content": chunk,
                        "metadata": {
                            "source": os.path.basename(file_path),
                            "file_path": file_path,
                            "chunk_index": i,
                            "total_chunks": len(chunks)
                        }
                    }
                )
                points.append(point)

            except Exception as e:
                logger.error(f"Error processing chunk {i} of {file_path}: {e}")
                continue

        # Upload to Qdrant
        if points:
            try:
                self.qdrant_client.upsert(
                    collection_name=self.collection_name,
                    points=points
                )
                logger.info(f"Successfully uploaded {len(points)} chunks from {file_path}")
                return len(points)
            except Exception as e:
                logger.error(f"Error uploading to Qdrant: {e}")
                return 0
        else:
            return 0

    def process_directory(self, directory: str) -> Dict[str, int]:
        """
        Process all supported documents in a directory
        Returns a dictionary of file names and chunk counts
        """
        supported_extensions = ['.pdf', '.docx', '.txt', '.md']
        results = {}

        directory_path = Path(directory)
        if not directory_path.exists():
            logger.error(f"Directory does not exist: {directory}")
            return results

        for file_path in directory_path.rglob('*'):
            if file_path.is_file() and file_path.suffix.lower() in supported_extensions:
                try:
                    chunk_count = self.process_document(str(file_path))
                    results[str(file_path)] = chunk_count
                except Exception as e:
                    logger.error(f"Error processing {file_path}: {e}")
                    results[str(file_path)] = 0

        return results

    def delete_document(self, file_path: str):
        """
        Delete all chunks from a document
        """
        try:
            # Search for all points with this file_path
            # Note: Qdrant doesn't have a direct "delete by filter" in all versions
            # This is a simplified approach
            logger.info(f"Deletion requested for: {file_path}")
            # In a production system, you'd want to implement proper deletion
            # by storing document IDs and removing them
        except Exception as e:
            logger.error(f"Error deleting document {file_path}: {e}")
