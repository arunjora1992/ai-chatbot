# 🔧 Troubleshooting Guide

## Network Error When Uploading Files from GUI

### **Symptom**
Getting "Network Error" when trying to upload files through the web interface.

### **Common Causes & Solutions**

#### **1. Backend Not Running**
```bash
# Check if backend is running
docker-compose ps

# Check backend logs
docker-compose logs backend

# Expected output should show:
# ✓ Using OpenAI API (or)
# ✓ Using local LLM (Ollama)
```

**Solution:**
```bash
# Restart backend
docker-compose restart backend

# Or rebuild if needed
docker-compose up -d --build backend
```

#### **2. CORS Issues**
The backend already has CORS configured to allow all origins, but check logs:

```bash
docker-compose logs backend | grep -i cors
```

**Solution:** Backend should show no CORS errors. If you see CORS errors, the backend might not be starting properly.

#### **3. Wrong API URL**
Check your browser console (F12 → Console tab) for the actual error.

**Solution:**
- The frontend should connect to `http://localhost:8000`
- If accessing from a different machine, update the URL:
```bash
# Edit docker-compose.yml
environment:
  - REACT_APP_API_URL=http://YOUR_SERVER_IP:8000
```

#### **4. File Size Limits**
By default, there might be upload size limits.

**Solution:** Check if your file is too large:
```bash
# Check file size
ls -lh your-file.pdf

# Files > 100MB might have issues
```

#### **5. Port Not Accessible**
```bash
# Test if backend is accessible
curl http://localhost:8000/health

# Expected output:
# {"status":"healthy","qdrant_connected":true,...}
```

**Solution:** If port not accessible:
```bash
# Check if port 8000 is in use
lsof -i :8000

# Kill conflicting process or change port
```

### **Quick Fix Commands**

```bash
# Full restart
docker-compose down
docker-compose up -d

# Check all services are healthy
docker-compose ps

# View real-time logs
docker-compose logs -f backend frontend

# Test backend health
curl http://localhost:8000/health

# Test from browser
# Open: http://localhost:8000/docs
# Try the /upload endpoint directly
```

### **Debug Mode**

Enable detailed logging:

```bash
# 1. Add to backend Dockerfile (for debugging)
# ENV PYTHONUNBUFFERED=1

# 2. Rebuild
docker-compose up -d --build backend

# 3. Watch logs
docker-compose logs -f backend
```

### **Network Error Resolution Steps**

1. **Verify Services Are Running:**
```bash
docker-compose ps
# All services should show "Up"
```

2. **Check Backend Health:**
```bash
curl http://localhost:8000/health
```

3. **Test Upload Endpoint:**
```bash
# Create a test file
echo "test content" > test.txt

# Upload using curl
curl -X POST http://localhost:8000/upload \
  -F "file=@test.txt" \
  -v

# Should return: {"message":"File uploaded...","chunks_created":1}
```

4. **Check Browser Console:**
- Open browser DevTools (F12)
- Go to Console tab
- Try uploading again
- Look for exact error message

5. **Common Error Messages:**

**"Failed to fetch"** → Backend not running or wrong URL
```bash
docker-compose restart backend
```

**"Network Error"** → CORS or connection issue
```bash
# Check if backend is accessible
curl http://localhost:8000/health
```

**"413 Payload Too Large"** → File too big
```bash
# Reduce file size or increase limit in backend
```

### **Still Having Issues?**

1. **Collect Debug Information:**
```bash
# Save logs
docker-compose logs backend > backend-logs.txt
docker-compose logs frontend > frontend-logs.txt

# Check backend health
curl http://localhost:8000/health > health-check.txt

# Check docker status
docker-compose ps > docker-status.txt
```

2. **Try Manual Upload:**
```bash
# Copy file directly to documents folder
cp your-file.pdf documents/

# Ingestion service should process it automatically
docker-compose logs ingestion
```

3. **Access API Documentation:**
Open http://localhost:8000/docs and try uploading through Swagger UI

### **Firewall Issues**

If running on a server:
```bash
# Allow port 8000
sudo ufw allow 8000/tcp

# Check if ports are open
sudo netstat -tlnp | grep -E '8000|3000'
```

### **Docker Network Issues**

```bash
# Recreate network
docker-compose down
docker network prune
docker-compose up -d
```

### **Quick Test Script**

Save as `test-upload.sh`:
```bash
#!/bin/bash
echo "Testing AI Chatbot Upload..."

echo "1. Checking backend health..."
curl -s http://localhost:8000/health | jq '.'

echo -e "\n2. Creating test file..."
echo "This is a test document for RAG." > test-upload.txt

echo -e "\n3. Uploading test file..."
curl -X POST http://localhost:8000/upload \
  -F "file=@test-upload.txt" \
  -s | jq '.'

echo -e "\n4. Checking documents..."
curl -s http://localhost:8000/documents | jq '.'

echo -e "\n5. Checking stats..."
curl -s http://localhost:8000/stats | jq '.'

rm test-upload.txt
echo -e "\nTest complete!"
```

Run it:
```bash
chmod +x test-upload.sh
./test-upload.sh
```

## Other Common Issues

### **Ollama Models Not Loading**
```bash
docker-compose -f docker-compose.local-llm.yml logs ollama-setup
# Wait for models to finish downloading
```

### **Qdrant Connection Failed**
```bash
# Check Qdrant is healthy
curl http://localhost:6333/health

# Restart Qdrant
docker-compose restart qdrant
```

### **Out of Memory**
```bash
# Check Docker memory
docker stats

# Increase Docker memory in Docker Desktop settings
# Recommended: 4GB minimum
```

### **Permission Denied on Documents Folder**
```bash
# Fix permissions
chmod -R 777 documents/

# Or set proper ownership
sudo chown -R $(whoami):$(whoami) documents/
```
