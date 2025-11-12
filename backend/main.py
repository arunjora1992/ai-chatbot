from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import os
import shutil
from pathlib import Path

app = FastAPI(title="AI Chatbot API", version="1.0.0")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize RAG engine based on configuration
USE_LOCAL_LLM = os.getenv("USE_LOCAL_LLM", "false").lower() == "true"

if USE_LOCAL_LLM:
    from rag_engine_local import RAGEngineLocal
    rag_engine = RAGEngineLocal(
        qdrant_host=os.getenv("QDRANT_HOST", "qdrant"),
        qdrant_port=int(os.getenv("QDRANT_PORT", "6333")),
        ollama_host=os.getenv("OLLAMA_HOST", "http://ollama:11434"),
        collection_name=os.getenv("COLLECTION_NAME", "documents"),
        embedding_model=os.getenv("EMBEDDING_MODEL", "nomic-embed-text:latest"),
        llm_model=os.getenv("LLM_MODEL", "llama3.2:latest")
    )
    print("✓ Using local LLM (Ollama)")
else:
    from rag_engine import RAGEngine
    openai_api_key = os.getenv("OPENAI_API_KEY")
    if not openai_api_key:
        raise ValueError("OPENAI_API_KEY environment variable is required when USE_LOCAL_LLM is not set to true")

    rag_engine = RAGEngine(
        qdrant_host=os.getenv("QDRANT_HOST", "qdrant"),
        qdrant_port=int(os.getenv("QDRANT_PORT", "6333")),
        openai_api_key=openai_api_key,
        collection_name=os.getenv("COLLECTION_NAME", "documents"),
        embedding_model=os.getenv("EMBEDDING_MODEL", "text-embedding-3-small"),
        llm_model=os.getenv("LLM_MODEL", "gpt-4o-mini")
    )
    print("✓ Using OpenAI API")


class ChatMessage(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    use_rag: bool = True


class ChatResponse(BaseModel):
    response: str
    conversation_id: str
    sources: List[dict] = []


class HealthResponse(BaseModel):
    status: str
    qdrant_connected: bool
    collection_exists: bool
    document_count: int


@app.get("/")
async def root():
    return {
        "message": "AI Chatbot API with RAG",
        "version": "1.0.0",
        "endpoints": {
            "chat": "/chat",
            "health": "/health",
            "collections": "/collections"
        }
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Check the health of the API and its dependencies"""
    try:
        health = rag_engine.health_check()
        return HealthResponse(**health)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat", response_model=ChatResponse)
async def chat(chat_message: ChatMessage):
    """
    Main chat endpoint with RAG support

    - **message**: The user's message
    - **conversation_id**: Optional conversation ID for context
    - **use_rag**: Whether to use RAG for this query (default: True)
    """
    try:
        if chat_message.use_rag:
            response = rag_engine.query_with_rag(
                query=chat_message.message,
                conversation_id=chat_message.conversation_id
            )
        else:
            response = rag_engine.query_without_rag(
                query=chat_message.message,
                conversation_id=chat_message.conversation_id
            )

        return ChatResponse(**response)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/collections")
async def list_collections():
    """List all available collections in Qdrant"""
    try:
        collections = rag_engine.list_collections()
        return {"collections": collections}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """Delete a conversation history"""
    try:
        rag_engine.clear_conversation(conversation_id)
        return {"message": f"Conversation {conversation_id} cleared"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats")
async def get_stats():
    """Get statistics about the document collection"""
    try:
        stats = rag_engine.get_collection_stats()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Upload a document for RAG processing

    Supported formats: PDF, DOCX, TXT, MD
    """
    try:
        # Check file extension
        allowed_extensions = ['.pdf', '.docx', '.txt', '.md']
        file_ext = Path(file.filename).suffix.lower()

        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type. Allowed types: {', '.join(allowed_extensions)}"
            )

        # Save file to documents directory
        documents_dir = Path("/documents")
        documents_dir.mkdir(exist_ok=True)

        file_path = documents_dir / file.filename

        # Save uploaded file
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Process the document using RAG engine
        from document_processor import DocumentProcessor
        from document_processor_local import DocumentProcessorLocal

        if USE_LOCAL_LLM:
            processor = DocumentProcessorLocal(
                qdrant_host=os.getenv("QDRANT_HOST", "qdrant"),
                qdrant_port=int(os.getenv("QDRANT_PORT", "6333")),
                ollama_host=os.getenv("OLLAMA_HOST", "http://ollama:11434"),
                collection_name=os.getenv("COLLECTION_NAME", "documents"),
                embedding_model=os.getenv("EMBEDDING_MODEL", "nomic-embed-text:latest")
            )
        else:
            processor = DocumentProcessor(
                qdrant_host=os.getenv("QDRANT_HOST", "qdrant"),
                qdrant_port=int(os.getenv("QDRANT_PORT", "6333")),
                openai_api_key=os.getenv("OPENAI_API_KEY"),
                collection_name=os.getenv("COLLECTION_NAME", "documents"),
                embedding_model=os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
            )

        chunk_count = processor.process_document(str(file_path))

        return {
            "message": "File uploaded and processed successfully",
            "filename": file.filename,
            "chunks_created": chunk_count,
            "file_size": file.size
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")


@app.get("/documents")
async def list_documents():
    """List all uploaded documents"""
    try:
        documents_dir = Path("/documents")
        if not documents_dir.exists():
            return {"documents": []}

        documents = []
        for file_path in documents_dir.rglob('*'):
            if file_path.is_file():
                documents.append({
                    "name": file_path.name,
                    "path": str(file_path.relative_to(documents_dir)),
                    "size": file_path.stat().st_size,
                    "modified": file_path.stat().st_mtime
                })

        return {"documents": documents}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/documents/{filename}")
async def delete_document(filename: str):
    """Delete an uploaded document"""
    try:
        file_path = Path("/documents") / filename
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="Document not found")

        file_path.unlink()
        return {"message": f"Document {filename} deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
