# 🖥️ Chạy Setup Trong Terminal IDE

## ✅ Terminal IDE của bạn HOÀN TOÀN OK!

**Phát hiện:**
```
✓ Terminal: Git Bash (trong IDE)
✓ Docker: Available
✓ Python: Available
✓ Docker-compose: Available
```

**→ Bạn có thể chạy TẤT CẢ lệnh ngay trong terminal IDE này!**

---

## 🚀 Cách 1: Chạy Script Bash (Recommended for Git Bash)

```bash
# Đảm bảo đang ở đúng folder
cd d:/Downloads/parlant-platform-main/parlant-platform-main

# Chạy setup script
./setup_in_ide.sh
```

**Hoặc:**
```bash
bash setup_in_ide.sh
```

---

## 🚀 Cách 2: Chạy Từng Lệnh (Manual)

Nếu bạn muốn control từng bước:

### Bước 1: Kiểm tra Docker
```bash
docker ps
# Nếu thấy lỗi → Start Docker Desktop trước
```

### Bước 2: Start Services
```bash
cd d:/Downloads/parlant-platform-main/parlant-platform-main

# Start databases
docker-compose up -d postgres redis

# Đợi 20 giây
sleep 20

# Check status
docker-compose ps
```

### Bước 3: Enable pgvector
```bash
docker-compose exec -T postgres psql -U parlant -d parlant_platform \
  -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

### Bước 4: Create Migration
```bash
python -m alembic revision --autogenerate -m "add_policy_document_tables"
```

### Bước 5: Apply Migration
```bash
python -m alembic upgrade head
```

### Bước 6: Verify Tables
```bash
docker-compose exec -T postgres psql -U parlant -d parlant_platform -c "\dt"

# Should see:
#   policy_documents
#   policy_document_chunks
```

### Bước 7: Create Uploads Directory
```bash
mkdir -p uploads/policy_documents
```

---

## 🚀 Cách 3: Chạy Windows Batch (Nếu dùng CMD/PowerShell trong IDE)

Nếu IDE terminal của bạn là **Command Prompt** hoặc **PowerShell**:

```bash
# Trong CMD
RUN_FULL_SETUP.bat

# Hoặc PowerShell
.\RUN_FULL_SETUP.bat
```

---

## 🎯 Sau Khi Setup Xong

### Start CRM Service (trong terminal IDE hiện tại)

```bash
docker-compose up crm-service
```

**Đợi message:**
```
INFO: Application startup complete.
INFO: Uvicorn running on http://0.0.0.0:8000
```

### Test Upload (mở terminal mới trong IDE)

**VSCode:** `Ctrl + Shift + `` (tạo terminal mới)
**PyCharm:** Click `+` tab ở terminal panel

```bash
cd d:/Downloads/parlant-platform-main/parlant-platform-main
python test_pdf_upload_real.py
```

---

## 🔍 Verify Everything

### 1. Check Containers
```bash
docker-compose ps

# Should see:
#   postgres (Up)
#   redis (Up)
#   crm-service (Up)
```

### 2. Check Database
```bash
docker-compose exec postgres psql -U parlant -d parlant_platform

# In psql:
\dt  # List tables
SELECT COUNT(*) FROM policy_documents;
\q   # Exit
```

### 3. Check API
```bash
# Test health
curl http://localhost:8003/health

# Or open browser:
# http://localhost:8003/docs
```

---

## 💡 Tips Cho Terminal IDE

### VSCode Tips
```bash
# Split terminal: Ctrl + Shift + 5
# New terminal: Ctrl + Shift + `
# Switch terminal: Ctrl + `

# Keep one terminal for service logs
# Use another for commands
```

### Keyboard Shortcuts
```bash
# Clear terminal: Ctrl + L
# Stop service: Ctrl + C
# Search in terminal: Ctrl + F
```

### Running in Background
```bash
# Start services in background
docker-compose up -d crm-service

# View logs
docker-compose logs -f crm-service

# Stop logs: Ctrl + C (logs only, service keeps running)
```

---

## 🐛 Troubleshooting

### Issue: "Permission denied" khi chạy .sh

**Solution:**
```bash
chmod +x setup_in_ide.sh
./setup_in_ide.sh
```

### Issue: "docker: command not found"

**Solution:**
1. Check Docker Desktop is running
2. Restart IDE terminal
3. Or use full path:
```bash
"/c/Program Files/Docker/Docker/resources/bin/docker" ps
```

### Issue: "python: command not found"

**Solution:**
```bash
# Try python3
python3 --version

# Or use full path
/c/Users/PC/AppData/Local/Programs/Python/Python311/python test_pdf_upload_real.py
```

### Issue: Terminal freeze after command

**Solution:**
- Press `Ctrl + C` to stop
- Check if Docker Desktop is still running
- Restart terminal in IDE

---

## 📊 So Sánh: IDE Terminal vs System Terminal

| Feature | IDE Terminal | System Terminal |
|---------|--------------|-----------------|
| **Convenience** | ✅ Same window as code | ❌ Separate window |
| **Docker commands** | ✅ Works | ✅ Works |
| **Python commands** | ✅ Works | ✅ Works |
| **Path handling** | ✅ Auto (in project) | ⚠️ Manual cd |
| **Color output** | ✅ Supported | ✅ Supported |
| **Tabs/Split** | ✅ Easy | ❌ Manual |
| **Logs viewing** | ✅ Same window | ❌ Switch window |

**→ IDE Terminal is BETTER for development!** 🎉

---

## 🎯 Recommended Workflow

### Terminal Layout trong IDE:

```
┌─────────────────────────────────────┐
│         Code Editor                 │
│                                     │
├──────────────┬──────────────────────┤
│  Terminal 1  │   Terminal 2         │
│  (Services)  │   (Commands)         │
│              │                      │
│ docker-      │ python test_...      │
│ compose up   │                      │
│ crm-service  │ curl ...             │
│              │                      │
│ [Logs here]  │ [Run commands here]  │
└──────────────┴──────────────────────┘
```

### Setup:
1. **Terminal 1:** Run `docker-compose up crm-service` (keep running)
2. **Terminal 2:** Run commands, tests, queries

---

## ✅ Quick Start Checklist

- [ ] Terminal IDE mở (Git Bash detected)
- [ ] Docker Desktop đang chạy (`docker ps` works)
- [ ] Đang ở folder project
- [ ] Chạy setup: `./setup_in_ide.sh` hoặc `bash setup_in_ide.sh`
- [ ] Setup completed successfully
- [ ] Start service: `docker-compose up crm-service` (Terminal 1)
- [ ] Test upload: `python test_pdf_upload_real.py` (Terminal 2)
- [ ] Check API: http://localhost:8003/docs

---

## 🎉 Summary

**Câu trả lời:** ✅ **CÓ, bạn CÓ THỂ chạy trong terminal IDE!**

**Lợi ích:**
- ✅ Không cần switch window
- ✅ Có syntax highlighting
- ✅ Có tabs/split terminals
- ✅ Integrated với code editor
- ✅ Git commands sẵn có

**Chạy ngay:**
```bash
cd d:/Downloads/parlant-platform-main/parlant-platform-main
./setup_in_ide.sh
```

**Hoặc từng lệnh:**
```bash
docker-compose up -d postgres redis
# ... (see "Cách 2" above)
```

---

**All commands work perfectly in your IDE terminal!** 🚀
