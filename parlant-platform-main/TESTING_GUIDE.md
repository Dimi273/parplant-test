# 🧪 Policy Document Feature - Testing Guide

## 📋 Prerequisites

- ✅ Python 3.11+ installed
- ✅ Docker Desktop running
- ✅ PDF file: `Phân Tích Toàn Diện Các Hàm Loss trong Survival An.pdf` in project root

## 🚀 Quick Start (Automated Setup)

### Option 1: Run Setup Script (Recommended)

```bash

cd d:\Downloads\parlant-platform-main\parlant-platform-main
setup_policy_feature.bat
```

This script will:
1. ✅ Create `.env` file if not exists
2. ✅ Start Docker services (PostgreSQL + Redis)
3. ✅ Wait for PostgreSQL to be ready
4. ✅ Enable pgvector extension
5. ✅ Create database migration
6. ✅ Apply migration to database
7. ✅ Create uploads directory

**Estimated time:** 5-10 minutes (first run)

---

## 🔧 Manual Setup (Step by Step)

### Step 1: Install Python Dependencies

```bash
cd d:\Downloads\parlant-platform-main\parlant-platform-main

# Install critical dependencies
pip install email-validator pgvector pdf2image sentence-transformers paddleocr paddlepaddle
```

### Step 2: Create .env File

```bash
# Copy example
copy .env.example .env

# Edit .env and update passwords if needed
notepad .env
```

### Step 3: Start Docker Services

```bash
# Start PostgreSQL and Redis
docker-compose up -d postgres redis

# Wait 10 seconds for services to initialize
timeout /t 10 /nobreak

# Check status
docker-compose ps
```

### Step 4: Enable pgvector Extension

```bash
# Connect to PostgreSQL and enable pgvector
docker-compose exec postgres psql -U parlant -d parlant_platform -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

### Step 5: Create Database Migration

```bash
# Generate migration for new tables
alembic revision --autogenerate -m "add_policy_document_tables"

# Apply migration
alembic upgrade head
```

You should see output like:
```
INFO  [alembic.runtime.migration] Running upgrade -> abc123, add_policy_document_tables
```

### Step 6: Create Uploads Directory

```bash
mkdir uploads\policy_documents
```

---

## ✅ Verify Setup

### 1. Check Database Tables

```bash
docker-compose exec postgres psql -U parlant -d parlant_platform
```

```sql
\dt  -- List all tables

-- You should see:
--   policy_documents
--   policy_document_chunks

\d policy_document_chunks  -- View chunk table structure

-- Check for vector column and HNSW index
\d+ policy_document_chunks
```

### 2. Check pgvector Extension

```sql
SELECT * FROM pg_extension WHERE extname = 'vector';
-- Should return 1 row
```

### 3. Test Python Imports

```bash
python -c "from crm_service.utils.text_chunker import TextChunker; print('OK')"
python -c "from crm_service.utils.embedding_service import EmbeddingService; print('OK')"
python -c "from crm_service.services.policy_document_service import PolicyDocumentService; print('OK')"
```

---

## 🧪 Test the Feature

### 1. Start CRM Service

```bash
# Start in foreground to see logs
docker-compose up crm-service

# OR start in background
docker-compose up -d crm-service

# Check logs
docker-compose logs -f crm-service
```

Wait for:
```
INFO: Application startup complete.
INFO: Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

### 2. Access API Documentation

Open in browser:
- **Swagger UI:** http://localhost:8003/docs
- **ReDoc:** http://localhost:8003/redoc

You should see new endpoints:
- `POST /policy-documents/upload`
- `POST /policy-documents/search`
- `GET /policy-documents/`
- `GET /policy-documents/{document_id}`
- `DELETE /policy-documents/{document_id}`

### 3. Run Automated Test

```bash
# Run the test script
python test_pdf_upload_real.py
```

**Expected output:**
```
======================================================================
POLICY DOCUMENT - REAL API TEST
======================================================================

[INFO] PDF file found: Phân Tích Toàn Diện Các Hàm Loss trong Survival An.pdf
[INFO] File size: X.XX MB

[1] Checking if CRM service is running...
[OK] CRM service is running: {'status': 'healthy', 'service': 'crm-service'}

[2] Uploading PDF to API...
[SUCCESS] PDF uploaded successfully!

Response:
{
  "document_id": "uuid-here",
  "filename": "Phân Tích Toàn Diện Các Hàm Loss trong Survival An.pdf",
  "document_type": "RETURN_POLICY",
  "total_chunks": 15,
  "file_size": 1024000,
  "uploaded_at": "2025-11-17T10:30:00Z"
}

[3] Testing search...
[SUCCESS] Search completed!
Query: chính sách đổi trả trong bao lâu?
Top results:
  [1] Similarity: 0.850
      Chunk 3: ...relevant text snippet...
```

---

## 🔍 Manual API Testing (with curl)

### Upload PDF

```bash
curl -X POST "http://localhost:8003/policy-documents/upload" \
  -H "X-Tenant-ID: test-tenant-001" \
  -F "file=@Phân Tích Toàn Diện Các Hàm Loss trong Survival An.pdf" \
  -F "document_type=RETURN_POLICY"
```

### Search Documents

```bash
curl -X POST "http://localhost:8003/policy-documents/search" \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: test-tenant-001" \
  -d '{
    "query": "chính sách đổi trả hàng",
    "k": 5,
    "document_type": "RETURN_POLICY"
  }'
```

### List All Documents

```bash
curl -X GET "http://localhost:8003/policy-documents/" \
  -H "X-Tenant-ID: test-tenant-001"
```

---

## 📊 Performance Benchmarks

### Expected Processing Times

| Operation | Time | Notes |
|-----------|------|-------|
| **PDF Upload** (1MB) | ~5-15s | Includes OCR + Embedding |
| **PDF Upload** (10MB) | ~30-60s | PaddleOCR processing |
| **Vector Search** | <500ms | With HNSW index |
| **List Documents** | <100ms | Simple query |

### Database Size Estimates

| Documents | Chunks | Storage | Notes |
|-----------|--------|---------|-------|
| 10 PDFs | ~150 chunks | ~50MB | Including vectors |
| 100 PDFs | ~1,500 chunks | ~500MB | Recommended for testing |
| 1,000 PDFs | ~15,000 chunks | ~5GB | Production scale |

---

## 🐛 Troubleshooting

### Issue 1: "ModuleNotFoundError: No module named 'pgvector'"

**Solution:**
```bash
pip install pgvector
```

### Issue 2: "Database connection failed"

**Solution:**
```bash
# Check if PostgreSQL is running
docker-compose ps

# Restart PostgreSQL
docker-compose restart postgres

# Check logs
docker-compose logs postgres
```

### Issue 3: "pgvector extension not found"

**Solution:**
```bash
# Enable extension manually
docker-compose exec postgres psql -U parlant -d parlant_platform -c "CREATE EXTENSION vector;"
```

### Issue 4: "OCR processing failed"

**Possible causes:**
- PaddleOCR not installed correctly
- PDF file corrupted
- Out of memory

**Solution:**
```bash
# Reinstall PaddleOCR
pip uninstall paddleocr paddlepaddle
pip install paddleocr paddlepaddle

# Try with a smaller PDF first
```

### Issue 5: "Vector search returns no results"

**Possible causes:**
- No documents uploaded yet
- Query doesn't match document content
- Embedding model not loaded

**Solution:**
```bash
# Check if documents exist
curl -X GET "http://localhost:8003/policy-documents/" -H "X-Tenant-ID: test-tenant-001"

# Try a simpler query
# Example: "policy" instead of complex Vietnamese text
```

---

## 📈 Next Steps

After successful testing:

1. **Production Setup:**
   - Use proper JWT authentication
   - Configure load balancing
   - Enable HTTPS
   - Set up monitoring

2. **Optimization:**
   - Tune HNSW index parameters
   - Implement caching (Redis)
   - Add rate limiting
   - Set up background job queue

3. **Security:**
   - Scan uploaded PDFs for malware
   - Implement file size limits per tenant
   - Add IP rate limiting
   - Enable audit logging

---

## 📞 Support

If you encounter issues not covered here:

1. Check service logs: `docker-compose logs crm-service`
2. Check database: `docker-compose exec postgres psql -U parlant -d parlant_platform`
3. Review migration: `alembic history`
4. Check code: Review files in `services/crm-service/src/crm_service/`

---

## 🎉 Success Criteria

Your setup is successful if:

- ✅ All Python imports work without errors
- ✅ Database tables created (`policy_documents`, `policy_document_chunks`)
- ✅ pgvector extension enabled
- ✅ HNSW index created on `embedding` column
- ✅ CRM service starts without errors
- ✅ API documentation accessible at http://localhost:8003/docs
- ✅ PDF upload completes successfully
- ✅ Search returns relevant results
- ✅ Vector similarity scores > 0.7 for relevant queries

---

**Last Updated:** 2025-11-17
**Version:** 1.0
