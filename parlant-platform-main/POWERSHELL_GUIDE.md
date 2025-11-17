# 🖥️ Chạy Setup Trong PowerShell

## ✅ Tình Hình Hiện Tại

Từ screenshots của bạn:
- ✅ Docker Desktop **ĐANG CHẠY** (green indicator)
- ⚠️ PowerShell terminal (KHÔNG phải Git Bash)
- ✅ Đang ở folder đúng: `D:\Downloads\parlant-platform-main\parlant-platform-main`
- ⚠️ Chưa có containers nào running

---

## 🚀 CHẠY SETUP NGAY (3 Lệnh)

### **Lệnh 1: Chạy PowerShell Script**

Trong terminal PowerShell hiện tại của bạn, gõ:

```powershell
.\Setup-PolicyFeature.ps1
```

**Nếu gặp lỗi "execution policy":**
```powershell
# Cho phép chạy script
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

# Rồi chạy lại
.\Setup-PolicyFeature.ps1
```

---

## 🔧 HOẶC: Chạy Từng Lệnh (Manual)

Nếu bạn muốn control từng bước:

### Bước 1: Check Docker
```powershell
docker ps
# Nếu thấy output (dù empty) là OK
```

### Bước 2: Start Services
```powershell
docker-compose up -d postgres redis
```

Đợi 20 giây:
```powershell
Start-Sleep -Seconds 20
```

Check status:
```powershell
docker-compose ps
```

### Bước 3: Enable pgvector
```powershell
docker-compose exec -T postgres psql -U parlant -d parlant_platform -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

### Bước 4: Create Migration
```powershell
python -m alembic revision --autogenerate -m "add_policy_document_tables"
```

### Bước 5: Apply Migration
```powershell
python -m alembic upgrade head
```

### Bước 6: Verify
```powershell
docker-compose exec -T postgres psql -U parlant -d parlant_platform -c "\dt"
```

Should see:
- `policy_documents`
- `policy_document_chunks`

### Bước 7: Create Directory
```powershell
New-Item -ItemType Directory -Path "uploads\policy_documents" -Force
```

---

## ✅ SAU KHI SETUP XONG

### Start CRM Service
```powershell
docker-compose up crm-service
```

**Đợi message:**
```
INFO: Application startup complete.
```

### Test Upload (Mở PowerShell terminal mới)
```powershell
python test_pdf_upload_real.py
```

---

## 🎯 Quick Commands

```powershell
# Check containers
docker-compose ps

# View logs
docker-compose logs crm-service

# Stop all
docker-compose down

# Restart service
docker-compose restart crm-service

# Check database
docker-compose exec postgres psql -U parlant -d parlant_platform
```

---

## 🐛 Troubleshooting

### Issue: "Execution policy error"

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### Issue: "docker command not found"

**Solution:** Docker Desktop đang chạy nhưng PATH chưa update
```powershell
# Restart PowerShell
# Or add to PATH temporarily
$env:Path += ";C:\Program Files\Docker\Docker\resources\bin"
```

### Issue: "Cannot connect to Docker daemon"

**Solution:**
1. Check Docker Desktop showing green "Running"
2. Wait 2-3 minutes after starting Docker
3. Close and reopen PowerShell

---

## 📊 What Each Command Does

| Command | Purpose | Time |
|---------|---------|------|
| `docker-compose up -d postgres redis` | Start databases | 20s |
| `CREATE EXTENSION vector` | Enable pgvector | 1s |
| `alembic revision` | Create migration | 5s |
| `alembic upgrade head` | Apply migration | 10s |
| `docker-compose up crm-service` | Start API service | 30s |

---

## 🎉 Expected Result

After running setup, you should see:

```
========================================================================
SETUP COMPLETED SUCCESSFULLY!
========================================================================

Database status:
 count
-------
     0
(1 row)

 count
-------
     0
(1 row)

Next steps:
  1. Start CRM service: docker-compose up crm-service
  2. Test upload: python test_pdf_upload_real.py
  3. Access API docs: http://localhost:8003/docs
```

---

## 💡 PowerShell Tips

### Split Terminal
```
Ctrl + Shift + 5  (VSCode)
```

### Clear Screen
```powershell
cls
# or
Clear-Host
```

### Stop Command
```
Ctrl + C
```

### Command History
```
Up/Down arrows
```

---

## ✅ Checklist

- [ ] Docker Desktop showing "Running" (green)
- [ ] PowerShell terminal open
- [ ] At folder: `D:\Downloads\parlant-platform-main\parlant-platform-main`
- [ ] Run: `.\Setup-PolicyFeature.ps1`
- [ ] Wait for "SETUP COMPLETED SUCCESSFULLY!"
- [ ] Run: `docker-compose up crm-service`
- [ ] Open new terminal
- [ ] Run: `python test_pdf_upload_real.py`
- [ ] See: `[SUCCESS] PDF uploaded successfully!`

---

## 🚀 START NOW

In your PowerShell terminal, just run:

```powershell
.\Setup-PolicyFeature.ps1
```

Or if that fails:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\Setup-PolicyFeature.ps1
```

---

**Everything is ready! Just run the script!** 🎉
