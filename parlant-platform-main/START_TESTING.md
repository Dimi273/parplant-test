# 🚀 START TESTING - Hướng Dẫn Chi Tiết

## ⚠️ BẮT ĐẦU TẠI ĐÂY

### Bước 1: Start Docker Desktop

**⚠️ QUAN TRỌNG: Docker Desktop phải đang chạy!**

1. **Mở Docker Desktop:**
   - Tìm "Docker Desktop" trong Start Menu
   - Click để mở ứng dụng
   - **Đợi** cho đến khi thấy màu xanh "Running" ở góc dưới

2. **Kiểm tra Docker đã chạy:**
   ```bash
   docker ps
   ```

   **Nếu thấy lỗi:** "docker daemon is not running"
   → Docker Desktop chưa start xong, đợi thêm 1-2 phút

3. **Khi Docker đã sẵn sàng:**
   ```bash
   docker --version
   # Output: Docker version 24.0.5, build ced0996

   docker ps
   # Output: CONTAINER ID   IMAGE   ...  (có thể empty, OK)
   ```

---

### Bước 2: Tạo .env File

```bash
cd d:\Downloads\parlant-platform-main\parlant-platform-main

# Kiểm tra .env có tồn tại chưa
dir .env

# Nếu chưa có, copy từ example
copy .env.example .env
```

**Nội dung mặc định trong .env.example đã OK, không cần sửa!**

---

### Bước 3: Start PostgreSQL và Redis

```bash
# Start database services
docker-compose up -d postgres redis

# Đợi 15 giây để services khởi động
timeout /t 15 /nobreak

# Kiểm tra services đã chạy chưa
docker-compose ps
```

**Kết quả mong đợi:**
```
NAME                          IMAGE          STATUS
parlant-platform-postgres-1   postgres:18    Up 10 seconds
parlant-platform-redis-1      redis:8-alpine Up 10 seconds
```

**Nếu STATUS là "Exited" hoặc "Restarting":**
```bash
# Xem logs để debug
docker-compose logs postgres
docker-compose logs redis
```

---

### Bước 4: Kiểm Tra PostgreSQL Sẵn Sàng

```bash
# Kiểm tra PostgreSQL đã ready chưa
docker-compose exec postgres pg_isready -U parlant

# Nếu thành công, output:
# /var/run/postgresql:5432 - accepting connections
```

**Nếu lỗi "No such container":**
- PostgreSQL chưa start xong
- Chạy lại: `docker-compose up -d postgres`
- Đợi thêm 10 giây

---

### Bước 5: Enable pgvector Extension

```bash
# Kích hoạt pgvector extension trong PostgreSQL
docker-compose exec postgres psql -U parlant -d parlant_platform -c "CREATE EXTENSION IF NOT EXISTS vector;"

# Output mong đợi:
# CREATE EXTENSION
```

**Verify extension đã enable:**
```bash
docker-compose exec postgres psql -U parlant -d parlant_platform -c "SELECT * FROM pg_extension WHERE extname = 'vector';"

# Nên thấy 1 dòng kết quả với extname = 'vector'
```

---

### Bước 6: Tạo Database Migration

```bash
cd d:\Downloads\parlant-platform-main\parlant-platform-main

# Tạo migration file
alembic revision --autogenerate -m "add_policy_document_tables"
```

**Output mong đợi:**
```
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.autogenerate.compare] Detected added table 'policy_documents'
INFO  [alembic.autogenerate.compare] Detected added table 'policy_document_chunks'
Generating D:\...\alembic\versions\xxxx_add_policy_document_tables.py ...  done
```

**Nếu gặp lỗi "ModuleNotFoundError":**
```bash
# Cài thêm dependencies
pip install alembic asyncpg
```

---

### Bước 7: Apply Migration

```bash
# Apply migration lên database
alembic upgrade head
```

**Output mong đợi:**
```
INFO  [alembic.runtime.migration] Running upgrade -> xxxx, add_policy_document_tables
```

**Verify tables đã được tạo:**
```bash
docker-compose exec postgres psql -U parlant -d parlant_platform -c "\dt"

# Nên thấy 2 tables mới:
# policy_documents
# policy_document_chunks
```

**Kiểm tra cột vector:**
```bash
docker-compose exec postgres psql -U parlant -d parlant_platform -c "\d policy_document_chunks"

# Nên thấy cột 'embedding' với type 'vector(768)'
```

---

### Bước 8: Tạo Uploads Directory

```bash
cd d:\Downloads\parlant-platform-main\parlant-platform-main

# Tạo thư mục uploads
mkdir uploads
mkdir uploads\policy_documents

# Kiểm tra
dir uploads
```

---

### Bước 9: Start CRM Service

```bash
# Start CRM service (chạy trong foreground để xem logs)
docker-compose up crm-service
```

**Đợi đến khi thấy:**
```
crm-service-1  | INFO:     Application startup complete.
crm-service-1  | INFO:     Uvicorn running on http://0.0.0.0:8000
```

**⚠️ Giữ terminal này mở, KHÔNG đóng!**

---

### Bước 10: Test Health Check

**Mở terminal MỚI (giữ CRM service chạy ở terminal cũ):**

```bash
# Kiểm tra service đã chạy chưa
curl http://localhost:8003/health

# Output mong đợi:
# {"status":"healthy","service":"crm-service","version":"0.1.0"}
```

**Hoặc mở browser:**
- http://localhost:8003/health
- http://localhost:8003/docs (Swagger UI)

---

### Bước 11: Test Upload PDF

**Trong terminal mới:**

```bash
cd d:\Downloads\parlant-platform-main\parlant-platform-main

# Chạy test script
python test_pdf_upload_real.py
```

**Kết quả mong đợi:**

```
======================================================================
POLICY DOCUMENT - REAL API TEST
======================================================================

[INFO] PDF file found: Phân Tích Toàn Diện Các Hàm Loss trong Survival An.pdf
[INFO] File size: X.XX MB

[1] Checking if CRM service is running...
[OK] CRM service is running: {'status': 'healthy', ...}

[2] Uploading PDF to API...
    Processing PDF with OCR... (this may take 30-60 seconds)
[SUCCESS] PDF uploaded successfully!

Response:
{
  "document_id": "uuid-here",
  "filename": "Phân Tích Toàn Diện Các Hàm Loss trong Survival An.pdf",
  "document_type": "RETURN_POLICY",
  "total_chunks": 15,
  "file_size": 1234567,
  "uploaded_at": "2025-11-17T..."
}

[3] Testing search...
[SUCCESS] Search completed!
Query: chính sách đổi trả trong bao lâu?
Total results: 3

Top results:
  [1] Similarity: 0.850
      Chunk 3: ...text from PDF...
```

---

## ✅ Success Checklist

- [x] Docker Desktop đang chạy
- [x] PostgreSQL container running
- [x] Redis container running
- [x] pgvector extension enabled
- [x] Migration applied successfully
- [x] Tables created (policy_documents, policy_document_chunks)
- [x] Uploads directory exists
- [x] CRM service started
- [x] Health check returns 200 OK
- [x] PDF uploaded successfully
- [x] Search returns results

---

## 🐛 Common Issues

### Issue 1: "docker daemon is not running"

**Solution:**
1. Open Docker Desktop application
2. Wait for green "Running" status
3. Try again

### Issue 2: "Connection refused" to PostgreSQL

**Solution:**
```bash
# Restart PostgreSQL
docker-compose restart postgres

# Wait 10 seconds
timeout /t 10 /nobreak

# Check logs
docker-compose logs postgres
```

### Issue 3: "No module named 'alembic'"

**Solution:**
```bash
pip install alembic asyncpg sqlalchemy
```

### Issue 4: "Cannot connect to CRM service"

**Solution:**
```bash
# Check if service is running
docker-compose ps

# Check logs
docker-compose logs crm-service

# Restart service
docker-compose restart crm-service
```

### Issue 5: "OCR processing failed"

**Solution:**
```bash
# Install PaddleOCR dependencies
pip install paddleocr paddlepaddle pdf2image

# Try with smaller PDF first
```

---

## 📊 Verify Everything Works

### 1. Check Database

```bash
docker-compose exec postgres psql -U parlant -d parlant_platform

# Count uploaded documents
SELECT COUNT(*) FROM policy_documents;

# Count chunks
SELECT COUNT(*) FROM policy_document_chunks;

# View first document
SELECT filename, document_type, total_chunks FROM policy_documents LIMIT 1;

# Exit
\q
```

### 2. Check API

```bash
# List all documents
curl http://localhost:8003/policy-documents/ \
  -H "X-Tenant-ID: test-tenant-001"

# Search
curl -X POST http://localhost:8003/policy-documents/search \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: test-tenant-001" \
  -d '{"query":"test","k":5}'
```

### 3. Check Logs

```bash
# CRM service logs
docker-compose logs crm-service | tail -50

# PostgreSQL logs
docker-compose logs postgres | tail -20
```

---

## 🎉 Next Steps

Sau khi test thành công:

1. **Try different queries:**
   - Upload thêm PDFs
   - Test search với queries khác nhau
   - Kiểm tra similarity scores

2. **Performance testing:**
   - Upload PDFs lớn (>10MB)
   - Test với nhiều documents cùng lúc
   - Measure search speed

3. **Integration:**
   - Integrate vào frontend
   - Add authentication
   - Deploy to production

---

**Good luck! 🚀**
