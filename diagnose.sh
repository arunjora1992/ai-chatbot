#!/bin/bash

# AI Chatbot Diagnostic Script
# Helps diagnose network and upload issues

echo "🔍 AI Chatbot Diagnostics"
echo "========================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

check_command() {
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓${NC} $1"
        return 0
    else
        echo -e "${RED}✗${NC} $1"
        return 1
    fi
}

# 1. Check if Docker is running
echo "1. Checking Docker..."
docker ps > /dev/null 2>&1
check_command "Docker is running"

# 2. Check if containers are running
echo ""
echo "2. Checking Containers..."
if docker-compose ps 2>/dev/null | grep -q "Up"; then
    echo -e "${GREEN}✓${NC} Docker Compose services are running"
    docker-compose ps
else
    echo -e "${RED}✗${NC} Docker Compose services are NOT running"
    echo "   Run: docker-compose up -d"
    exit 1
fi

# 3. Check Backend Health
echo ""
echo "3. Checking Backend Health..."
HEALTH_CHECK=$(curl -s http://localhost:8000/health 2>/dev/null)
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓${NC} Backend is responding"
    echo "   Response: $HEALTH_CHECK"
else
    echo -e "${RED}✗${NC} Backend is NOT responding on port 8000"
    echo "   Checking backend logs:"
    docker-compose logs --tail=20 backend
    exit 1
fi

# 4. Check Qdrant
echo ""
echo "4. Checking Qdrant..."
QDRANT_HEALTH=$(curl -s http://localhost:6333/health 2>/dev/null)
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓${NC} Qdrant is responding"
else
    echo -e "${YELLOW}⚠${NC} Qdrant might not be accessible"
fi

# 5. Check Frontend
echo ""
echo "5. Checking Frontend..."
FRONTEND_CHECK=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:3000 2>/dev/null)
if [ "$FRONTEND_CHECK" = "200" ]; then
    echo -e "${GREEN}✓${NC} Frontend is responding"
else
    echo -e "${YELLOW}⚠${NC} Frontend might not be ready yet (status: $FRONTEND_CHECK)"
fi

# 6. Test File Upload
echo ""
echo "6. Testing File Upload..."
echo "Creating test file..."
TEST_FILE="/tmp/test-chatbot-upload.txt"
echo "This is a test document for the AI chatbot RAG system." > "$TEST_FILE"

echo "Attempting upload..."
UPLOAD_RESPONSE=$(curl -s -X POST http://localhost:8000/upload \
  -F "file=@$TEST_FILE" \
  2>&1)

if echo "$UPLOAD_RESPONSE" | grep -q "successfully"; then
    echo -e "${GREEN}✓${NC} File upload is WORKING!"
    echo "   Response: $UPLOAD_RESPONSE"
else
    echo -e "${RED}✗${NC} File upload FAILED"
    echo "   Response: $UPLOAD_RESPONSE"
    echo ""
    echo "   Possible issues:"
    echo "   - Backend not processing uploads correctly"
    echo "   - Document processor error"
    echo "   - Qdrant connection issue"
    echo ""
    echo "   Checking backend logs:"
    docker-compose logs --tail=30 backend
fi

rm -f "$TEST_FILE"

# 7. Check Environment Variables
echo ""
echo "7. Checking Configuration..."
if [ -f .env ]; then
    echo -e "${GREEN}✓${NC} .env file exists"

    if grep -q "USE_LOCAL_LLM=true" .env; then
        echo "   Mode: Local LLM (Ollama)"
    else
        echo "   Mode: Cloud (OpenAI)"
        if grep -q "OPENAI_API_KEY=sk-" .env; then
            echo -e "   ${GREEN}✓${NC} OpenAI API Key is set"
        else
            echo -e "   ${YELLOW}⚠${NC} OpenAI API Key might not be set correctly"
        fi
    fi
else
    echo -e "${RED}✗${NC} .env file NOT found"
    echo "   Run: cp .env.example .env"
fi

# 8. Check Documents Directory
echo ""
echo "8. Checking Documents Directory..."
if [ -d "./documents" ]; then
    FILE_COUNT=$(find ./documents -type f | wc -l)
    echo -e "${GREEN}✓${NC} Documents directory exists"
    echo "   Files in documents/: $FILE_COUNT"

    if [ $FILE_COUNT -gt 0 ]; then
        echo "   Latest files:"
        ls -lht ./documents | head -5
    fi
else
    echo -e "${RED}✗${NC} Documents directory NOT found"
fi

# 9. Check Network Connectivity
echo ""
echo "9. Checking Network Connectivity..."
if curl -s http://localhost:8000/docs > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Backend API documentation is accessible"
    echo "   Visit: http://localhost:8000/docs"
else
    echo -e "${RED}✗${NC} Cannot access API documentation"
fi

# 10. Check Logs for Errors
echo ""
echo "10. Checking Recent Errors..."
ERROR_COUNT=$(docker-compose logs --tail=100 2>/dev/null | grep -i "error" | wc -l)
if [ $ERROR_COUNT -eq 0 ]; then
    echo -e "${GREEN}✓${NC} No recent errors in logs"
else
    echo -e "${YELLOW}⚠${NC} Found $ERROR_COUNT errors in recent logs"
    echo "   Recent errors:"
    docker-compose logs --tail=100 | grep -i "error" | tail -5
fi

# Summary
echo ""
echo "========================="
echo "📊 Diagnostic Summary"
echo "========================="
echo ""

# Overall health check
BACKEND_OK=$(curl -s http://localhost:8000/health 2>/dev/null | grep -q "healthy" && echo "yes" || echo "no")
UPLOAD_OK=$(echo "$UPLOAD_RESPONSE" | grep -q "successfully" && echo "yes" || echo "no")

if [ "$BACKEND_OK" = "yes" ] && [ "$UPLOAD_OK" = "yes" ]; then
    echo -e "${GREEN}✓ System Status: HEALTHY${NC}"
    echo ""
    echo "Your AI Chatbot is working correctly!"
    echo ""
    echo "Access points:"
    echo "  - Frontend:  http://localhost:3000"
    echo "  - Backend:   http://localhost:8000"
    echo "  - API Docs:  http://localhost:8000/docs"
    echo "  - Qdrant:    http://localhost:6333/dashboard"
else
    echo -e "${RED}✗ System Status: ISSUES DETECTED${NC}"
    echo ""
    echo "Recommendations:"

    if [ "$BACKEND_OK" = "no" ]; then
        echo "  1. Restart backend: docker-compose restart backend"
        echo "  2. Check backend logs: docker-compose logs backend"
    fi

    if [ "$UPLOAD_OK" = "no" ]; then
        echo "  3. Check document processor logs: docker-compose logs ingestion"
        echo "  4. Verify Qdrant connection: curl http://localhost:6333/health"
    fi

    echo ""
    echo "For detailed troubleshooting, see: TROUBLESHOOTING.md"
fi

echo ""
echo "Run 'docker-compose logs -f' to view live logs"
echo ""
