#!/bin/bash

# Quick Fix Script for Network Upload Errors
# This script attempts to automatically fix common issues

echo "🔧 AI Chatbot Network Error Fix"
echo "================================"
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "This script will attempt to fix network/upload errors."
echo ""
read -p "Continue? (y/n) " -n 1 -r
echo ""

if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Aborted."
    exit 0
fi

echo ""
echo "Step 1: Stopping all services..."
docker-compose down
echo -e "${GREEN}✓${NC} Services stopped"

echo ""
echo "Step 2: Removing old volumes (optional)..."
read -p "Remove volumes? This will delete all data (y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    docker-compose down -v
    echo -e "${GREEN}✓${NC} Volumes removed"
else
    echo "Keeping existing volumes"
fi

echo ""
echo "Step 3: Rebuilding containers..."
docker-compose build --no-cache
echo -e "${GREEN}✓${NC} Containers rebuilt"

echo ""
echo "Step 4: Starting services..."
docker-compose up -d
echo -e "${GREEN}✓${NC} Services started"

echo ""
echo "Step 5: Waiting for services to be ready..."
sleep 10

echo ""
echo "Step 6: Checking backend health..."
for i in {1..30}; do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC} Backend is healthy!"
        break
    else
        echo "Waiting for backend... ($i/30)"
        sleep 2
    fi
done

echo ""
echo "Step 7: Testing file upload..."
echo "Test content for RAG" > /tmp/test-fix.txt
UPLOAD_TEST=$(curl -s -X POST http://localhost:8000/upload -F "file=@/tmp/test-fix.txt" 2>&1)

if echo "$UPLOAD_TEST" | grep -q "successfully"; then
    echo -e "${GREEN}✓${NC} Upload test SUCCESSFUL!"
    echo ""
    echo "================================"
    echo -e "${GREEN}✓ Fix Complete!${NC}"
    echo "================================"
    echo ""
    echo "Your chatbot should now work correctly."
    echo "Access it at: http://localhost:3000"
    echo ""
else
    echo -e "${RED}✗${NC} Upload test FAILED"
    echo ""
    echo "Response: $UPLOAD_TEST"
    echo ""
    echo "Additional steps needed:"
    echo "1. Check backend logs: docker-compose logs backend"
    echo "2. Verify .env configuration"
    echo "3. Run diagnostics: ./diagnose.sh"
    echo "4. See TROUBLESHOOTING.md for more help"
fi

rm -f /tmp/test-fix.txt

echo ""
echo "View logs with: docker-compose logs -f"
echo ""
