# AI Chatbot with RAG (Retrieval-Augmented Generation)

A complete, production-ready AI chatbot application with RAG capabilities, built with React, FastAPI, Qdrant, and Docker Compose. Features both cloud-based (OpenAI) and local LLM options (Ollama).

![AI Chatbot Banner](https://img.shields.io/badge/AI-Chatbot-blue) ![Docker](https://img.shields.io/badge/Docker-Compose-2496ED) ![Python](https://img.shields.io/badge/Python-3.11-3776AB) ![React](https://img.shields.io/badge/React-18-61DAFB)

## ✨ Features

### 🎯 Core Features
- **RAG-Powered Responses**: Retrieval-Augmented Generation for accurate, context-aware answers
- **Multiple LLM Options**:
  - Cloud: OpenAI (GPT-4o, GPT-4o-mini, GPT-3.5-turbo)
  - Local: Ollama (Llama 3.2, Mistral, Code Llama, etc.)
- **Vector Database**: Qdrant for efficient similarity search
- **Document Processing**: Automatic ingestion of PDF, DOCX, TXT, and MD files
- **Conversation Memory**: Maintains context throughout conversations
- **Chat History**: Save and resume previous conversations

### 🎨 User Interface
- **Modern React UI**: Beautiful, responsive chat interface
- **Sidebar Navigation**: Easy access to chat history
- **Document Management**: Upload and manage documents directly from the web UI
- **Settings Panel**: Configure models, temperature, and other parameters
- **Export Functionality**: Export conversations as JSON
- **Source Attribution**: View document sources for each response

### 🔧 Technical Features
- **Containerized**: Complete Docker Compose setup
- **Auto-scaling**: Document ingestion watches for new files
- **Health Monitoring**: Built-in health check endpoints
- **CORS Enabled**: Ready for cross-origin requests
- **Hot Reload**: Development mode with live reload

## 📋 Prerequisites

- Docker and Docker Compose installed
- OpenAI API key (for cloud option) OR local GPU (optional, for Ollama)
- At least 4GB RAM available for Docker
- 10GB free disk space

## 🚀 Quick Start

### Option 1: Using OpenAI (Recommended for Quick Start)

1. **Clone and setup**:
```bash
git clone <your-repo-url>
cd ai-chatbot
```

2. **Configure environment**:
```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:
```env
OPENAI_API_KEY=your_actual_api_key_here
```

3. **Start the application**:
```bash
docker-compose up -d
```

4. **Access the application**:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs
- Qdrant Dashboard: http://localhost:6333/dashboard

### Option 2: Using Local LLM (Ollama)

1. **Clone and setup**:
```bash
git clone <your-repo-url>
cd ai-chatbot
```

2. **Configure environment**:
```bash
cp .env.example .env
```

Edit `.env`:
```env
USE_LOCAL_LLM=true
OLLAMA_HOST=http://ollama:11434
```

3. **Start with Ollama**:
```bash
docker-compose -f docker-compose.local-llm.yml up -d
```

> **Note**: First startup will take longer as it downloads LLM models (several GB)

4. **Access the application**:
Same URLs as Option 1

## 📁 Project Structure

```
ai-chatbot/
├── backend/                 # FastAPI backend
│   ├── main.py             # API endpoints
│   ├── rag_engine.py       # RAG implementation (OpenAI)
│   ├── rag_engine_local.py # RAG implementation (Ollama)
│   ├── document_processor.py # Document processing
│   ├── requirements.txt    # Python dependencies
│   └── Dockerfile
├── frontend/                # React frontend
│   ├── src/
│   │   ├── App.js          # Main application component
│   │   ├── DocumentsModal.js # Document management modal
│   │   └── App.css         # Styling
│   ├── package.json
│   └── Dockerfile
├── ingestion/               # Document ingestion service
│   ├── watch_documents.py  # File watcher
│   ├── document_processor.py
│   ├── requirements.txt
│   └── Dockerfile
├── documents/               # Upload documents here
├── docker-compose.yml       # Main compose file (OpenAI)
├── docker-compose.local-llm.yml # Compose file with Ollama
├── .env.example            # Environment template
└── README.md

```

## 📖 Usage Guide

### Adding Documents

#### Method 1: Web Upload (Recommended)
1. Open http://localhost:3000
2. Click **📁 Documents** button
3. Click **📤 Upload Document**
4. Select your file (PDF, DOCX, TXT, or MD)
5. Wait for processing confirmation

#### Method 2: Direct File Copy
```bash
# Copy documents to the watched directory
cp your-document.pdf documents/
```

The ingestion service will automatically:
- Detect the new file
- Extract text content
- Chunk the document
- Generate embeddings
- Store in Qdrant vector database

### Chatting

1. Open http://localhost:3000
2. Toggle **Use RAG** checkbox to enable/disable document retrieval
3. Type your message and press Enter
4. View sources by clicking on **📚 Sources** in responses

### Managing Settings

1. Click **⚙️ Settings** button
2. Configure:
   - **LLM Model**: Choose your language model
   - **Embedding Model**: Select embedding model
   - **Temperature**: Control randomness (0-2)
   - **Max Tokens**: Set response length

### Working with Chat History

- **New Chat**: Click ➕ button in sidebar
- **Load Previous Chat**: Click on any chat in the sidebar
- **Delete Chat**: Click 🗑️ button next to a chat
- **Export Chat**: Click 💾 Export button

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENAI_API_KEY` | OpenAI API key | Required for cloud option |
| `QDRANT_HOST` | Qdrant hostname | `qdrant` |
| `QDRANT_PORT` | Qdrant port | `6333` |
| `LLM_MODEL` | Language model | `gpt-4o-mini` |
| `EMBEDDING_MODEL` | Embedding model | `text-embedding-3-small` |
| `COLLECTION_NAME` | Qdrant collection name | `documents` |
| `USE_LOCAL_LLM` | Use Ollama instead of OpenAI | `false` |
| `OLLAMA_HOST` | Ollama hostname | `http://ollama:11434` |

### Supported Models

#### OpenAI LLMs
- `gpt-4o` - Most capable, higher cost
- `gpt-4o-mini` - Balanced performance/cost (recommended)
- `gpt-4-turbo` - Fast and capable
- `gpt-3.5-turbo` - Fast and economical

#### OpenAI Embeddings
- `text-embedding-3-small` - Efficient (recommended)
- `text-embedding-3-large` - Higher quality
- `text-embedding-ada-002` - Legacy option

#### Ollama LLMs (Local)
- `llama3.2:latest` - Meta's latest (recommended)
- `llama2:latest` - Previous version
- `mistral:latest` - Fast and capable
- `codellama:latest` - Optimized for code

#### Ollama Embeddings (Local)
- `nomic-embed-text:latest` - Efficient (recommended)
- `mxbai-embed-large:latest` - Higher quality

## 🛠️ Development

### Running in Development Mode

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload

# Frontend
cd frontend
npm install
npm start
```

### Viewing Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f ingestion
```

### Rebuilding After Changes

```bash
docker-compose down
docker-compose build
docker-compose up -d
```

## 📊 API Documentation

### Endpoints

#### Chat
- **POST** `/chat` - Send a message
  ```json
  {
    "message": "What is machine learning?",
    "conversation_id": "optional-uuid",
    "use_rag": true
  }
  ```

#### Documents
- **POST** `/upload` - Upload a document
- **GET** `/documents` - List all documents
- **DELETE** `/documents/{filename}` - Delete a document

#### System
- **GET** `/health` - Health check
- **GET** `/stats` - Get collection statistics
- **GET** `/collections` - List all collections

Full API documentation available at: http://localhost:8000/docs

## 🐛 Troubleshooting

### Port Already in Use
```bash
# Change ports in docker-compose.yml
ports:
  - "3001:3000"  # Frontend
  - "8001:8000"  # Backend
```

### Out of Memory
```bash
# Increase Docker memory limit in Docker Desktop settings
# Recommended: At least 4GB RAM
```

### Models Not Loading (Ollama)
```bash
# Check Ollama logs
docker-compose -f docker-compose.local-llm.yml logs ollama-setup

# Manually pull models
docker-compose exec ollama ollama pull llama3.2
docker-compose exec ollama ollama pull nomic-embed-text
```

### Document Not Processing
```bash
# Check ingestion logs
docker-compose logs ingestion

# Verify document format
# Supported: .pdf, .docx, .txt, .md
```

### Frontend Can't Connect to Backend
```bash
# Check if backend is running
curl http://localhost:8000/health

# Check CORS settings in backend/main.py
# Verify REACT_APP_API_URL in frontend
```

## 🔐 Security Considerations

- **API Keys**: Never commit `.env` file to version control
- **CORS**: Configure allowed origins in production
- **File Upload**: Implement file size limits and scanning in production
- **Authentication**: Add user authentication for production deployment
- **Rate Limiting**: Implement rate limiting for API endpoints

## 📦 Production Deployment

### Using Docker Compose

```bash
# Use production environment file
cp .env.example .env.production

# Edit production settings
# Start with production compose file
docker-compose -f docker-compose.yml up -d
```

### Environment-specific Settings

```bash
# Production
docker-compose --env-file .env.production up -d

# Staging
docker-compose --env-file .env.staging up -d
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **OpenAI** - GPT models and embeddings
- **Qdrant** - Vector database
- **Ollama** - Local LLM runtime
- **FastAPI** - Modern Python web framework
- **React** - UI framework

## 📧 Support

For issues and questions:
- Open an issue on GitHub
- Check existing issues for solutions
- Review troubleshooting section above

## 🗺️ Roadmap

- [ ] Multi-user support with authentication
- [ ] Advanced document management (folders, tags)
- [ ] Streaming responses
- [ ] Multi-language support
- [ ] Mobile app
- [ ] Voice input/output
- [ ] Integration with more LLM providers
- [ ] Custom prompt templates
- [ ] Analytics dashboard

---

**Made with ❤️ for the AI community**

## 🔧 Troubleshooting Network/Upload Errors

### Quick Diagnosis

If you're getting network errors when uploading files:

```bash
# Run the diagnostic script
./diagnose.sh
```

### Quick Fix

```bash
# Automated fix for common issues
./fix-network-error.sh
```

### Manual Steps

1. **Check if services are running:**
```bash
docker-compose ps
# All should show "Up"
```

2. **Test backend directly:**
```bash
curl http://localhost:8000/health
# Should return: {"status":"healthy",...}
```

3. **Test upload from command line:**
```bash
echo "test" > test.txt
curl -X POST http://localhost:8000/upload -F "file=@test.txt"
# Should return success message
```

4. **Check browser console:**
- Open DevTools (F12) → Console
- Look for the exact error message
- Common issues:
  - "Failed to fetch" = Backend not running
  - "Network Error" = Connection blocked
  - CORS error = Configuration issue

5. **View logs:**
```bash
docker-compose logs -f backend
# Look for errors when uploading
```

### Common Solutions

**Backend not responding:**
```bash
docker-compose restart backend
```

**Upload endpoint not working:**
```bash
# Rebuild and restart
docker-compose down
docker-compose up -d --build
```

**File size too large:**
- Default limit is based on Docker settings
- Try with smaller files first (<10MB)

**Port 8000 already in use:**
```bash
# Find what's using port 8000
lsof -i :8000

# Kill the process or change port in docker-compose.yml
```

For detailed troubleshooting, see **[TROUBLESHOOTING.md](TROUBLESHOOTING.md)**

---
