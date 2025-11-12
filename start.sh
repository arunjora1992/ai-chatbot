#!/bin/bash

# AI Chatbot Quick Start Script
# This script helps you quickly start the AI chatbot with the right configuration

set -e

echo "🤖 AI Chatbot Setup"
echo "==================="
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "✓ .env file created"
    echo ""
    echo "⚠️  Please edit .env and configure your settings:"
    echo "   - For OpenAI: Add your OPENAI_API_KEY"
    echo "   - For Local LLM: Set USE_LOCAL_LLM=true"
    echo ""
    read -p "Press Enter to continue after editing .env..."
fi

# Source the .env file
export $(cat .env | grep -v '^#' | xargs)

echo ""
echo "🔍 Configuration Check"
echo "======================"

USE_LOCAL_LLM_VALUE=$(echo "${USE_LOCAL_LLM:-false}" | tr '[:upper:]' '[:lower:]')

if [ "$USE_LOCAL_LLM_VALUE" = "true" ]; then
    echo "✓ Mode: Local LLM (Ollama)"
    echo "  - LLM Model: ${LLM_MODEL:-llama3.2:latest}"
    echo "  - Embedding Model: ${EMBEDDING_MODEL:-nomic-embed-text:latest}"
    echo "  - Ollama Host: ${OLLAMA_HOST:-http://ollama:11434}"
    echo ""
    echo "⚠️  First start will download models (~3-5 GB)"
    echo "   This may take 10-30 minutes depending on your connection"
    echo ""
    read -p "Start with Ollama? (y/n) " -n 1 -r
    echo ""
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo ""
        echo "🚀 Starting AI Chatbot with Ollama..."
        docker-compose -f docker-compose.local-llm.yml up -d

        echo ""
        echo "⏳ Waiting for Ollama models to download..."
        echo "   You can monitor progress with: docker-compose -f docker-compose.local-llm.yml logs -f ollama-setup"
    fi
else
    echo "✓ Mode: Cloud (OpenAI)"

    if [ -z "$OPENAI_API_KEY" ]; then
        echo "❌ Error: OPENAI_API_KEY is not set in .env"
        echo ""
        echo "Please edit .env and add your OpenAI API key:"
        echo "  OPENAI_API_KEY=your_actual_key_here"
        echo ""
        echo "Get your API key from: https://platform.openai.com/api-keys"
        exit 1
    fi

    echo "  - LLM Model: ${LLM_MODEL:-gpt-4o-mini}"
    echo "  - Embedding Model: ${EMBEDDING_MODEL:-text-embedding-3-small}"
    echo "  - API Key: ${OPENAI_API_KEY:0:10}..."
    echo ""
    read -p "Start with OpenAI? (y/n) " -n 1 -r
    echo ""
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo ""
        echo "🚀 Starting AI Chatbot with OpenAI..."
        docker-compose up -d
    fi
fi

echo ""
echo "✅ Setup Complete!"
echo ""
echo "📱 Access your chatbot:"
echo "   Frontend:  http://localhost:3000"
echo "   Backend:   http://localhost:8000"
echo "   API Docs:  http://localhost:8000/docs"
echo "   Qdrant:    http://localhost:6333/dashboard"
echo ""
echo "📊 View logs:"
if [ "$USE_LOCAL_LLM_VALUE" = "true" ]; then
    echo "   docker-compose -f docker-compose.local-llm.yml logs -f"
else
    echo "   docker-compose logs -f"
fi
echo ""
echo "🛑 Stop services:"
if [ "$USE_LOCAL_LLM_VALUE" = "true" ]; then
    echo "   docker-compose -f docker-compose.local-llm.yml down"
else
    echo "   docker-compose down"
fi
echo ""
