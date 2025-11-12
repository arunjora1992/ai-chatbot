import os
import time
import logging
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from document_processor import DocumentProcessor

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DocumentHandler(FileSystemEventHandler):
    """Handle file system events for document processing"""

    def __init__(self, processor: DocumentProcessor):
        self.processor = processor
        self.supported_extensions = ['.pdf', '.docx', '.txt', '.md']

    def on_created(self, event):
        """Handle new file creation"""
        if event.is_directory:
            return

        file_path = event.src_path
        if Path(file_path).suffix.lower() in self.supported_extensions:
            logger.info(f"New file detected: {file_path}")
            time.sleep(1)  # Wait for file to be fully written
            try:
                self.processor.process_document(file_path)
            except Exception as e:
                logger.error(f"Error processing new file {file_path}: {e}")

    def on_modified(self, event):
        """Handle file modification"""
        if event.is_directory:
            return

        file_path = event.src_path
        if Path(file_path).suffix.lower() in self.supported_extensions:
            logger.info(f"File modified: {file_path}")
            time.sleep(1)  # Wait for file to be fully written
            try:
                self.processor.process_document(file_path)
            except Exception as e:
                logger.error(f"Error processing modified file {file_path}: {e}")


def main():
    """Main function to watch directory and process documents"""

    # Get configuration from environment
    qdrant_host = os.getenv("QDRANT_HOST", "qdrant")
    qdrant_port = int(os.getenv("QDRANT_PORT", "6333"))
    openai_api_key = os.getenv("OPENAI_API_KEY")
    collection_name = os.getenv("COLLECTION_NAME", "documents")
    embedding_model = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
    watch_directory = os.getenv("WATCH_DIRECTORY", "/documents")

    if not openai_api_key:
        logger.error("OPENAI_API_KEY environment variable is required")
        return

    # Initialize processor
    logger.info("Initializing document processor...")
    processor = DocumentProcessor(
        qdrant_host=qdrant_host,
        qdrant_port=qdrant_port,
        openai_api_key=openai_api_key,
        collection_name=collection_name,
        embedding_model=embedding_model
    )

    # Process existing documents
    logger.info(f"Processing existing documents in {watch_directory}...")
    results = processor.process_directory(watch_directory)
    total_chunks = sum(results.values())
    logger.info(f"Initial processing complete: {len(results)} files, {total_chunks} chunks")

    # Set up file watcher
    logger.info(f"Starting file watcher for {watch_directory}...")
    event_handler = DocumentHandler(processor)
    observer = Observer()
    observer.schedule(event_handler, watch_directory, recursive=True)
    observer.start()

    logger.info("Document ingestion service is running. Press Ctrl+C to stop.")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Stopping document ingestion service...")
        observer.stop()

    observer.join()
    logger.info("Document ingestion service stopped")


if __name__ == "__main__":
    main()
