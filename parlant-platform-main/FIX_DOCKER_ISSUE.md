# 🔧 Fix Docker Hanging Issue

## 🔴 Current Problem

Script is **stuck** at `[1/8] Checking Docker...`

This means:
- Docker Desktop is running BUT
- Docker daemon is not responding
- `docker ps` command is hanging

---

## 🛑 STEP 1: Stop the Script

In your PowerShell terminal, press:

```
Ctrl + C
```

Press it **2-3 times** if needed to force stop.

---

## 🔄 STEP 2: Restart Docker Desktop

### Option A: Quick Restart
1. Right-click Docker Desktop icon in system tray
2. Click **"Restart"**
3. Wait **3-5 minutes** for full restart

### Option B: Full Restart
1. Right-click Docker Desktop → **"Quit Docker Desktop"**
2. Wait 30 seconds
3. Start Docker Desktop again from Start Menu
4. Wait for green "Running" status
5. Wait **EXTRA 2 minutes** after green status appears

---

## ✅ STEP 3: Verify Docker Works

After Docker restart, test in PowerShell:

```powershell
# This should return quickly (within 2 seconds)
docker ps
```

**If it hangs again:**
- Docker has a serious issue
- Need to reset Docker to factory settings

---

## 🚀 STEP 4: Run Manual Setup (Safer)

Instead of the script, run commands **one by one**:

### Command 1: Check Docker
```powershell
docker ps
```
**Wait for output (should be instant)**

### Command 2: Start Databases
```powershell
docker-compose up -d postgres redis
```
**Wait for:**
```
✔ Container parlant-platform-postgres-1  Started
✔ Container parlant-platform-redis-1     Started
```

### Command 3: Wait
```powershell
Write-Host "Waiting 30 seconds for services to start..."
Start-Sleep -Seconds 30
```

### Command 4: Check Services
```powershell
docker-compose ps
```
**Should see postgres and redis running**

### Command 5: Wait for PostgreSQL Ready
```powershell
# Try this until it works (may take 3-5 tries)
docker-compose exec -T postgres pg_isready -U parlant
```
**Keep running until you see:**
```
/var/run/postgresql:5432 - accepting connections
```

### Command 6: Enable pgvector
```powershell
docker-compose exec -T postgres psql -U parlant -d parlant_platform -c "CREATE EXTENSION IF NOT EXISTS vector;"
```
**Should see:** `CREATE EXTENSION`

### Command 7: Create Migration
```powershell
python -m alembic revision --autogenerate -m "add_policy_document_tables"
```

### Command 8: Apply Migration
```powershell
python -m alembic upgrade head
```

### Command 9: Verify
```powershell
docker-compose exec -T postgres psql -U parlant -d parlant_platform -c "\dt"
```
**Should see tables including policy_documents**

### Command 10: Create Directory
```powershell
New-Item -ItemType Directory -Path "uploads\policy_documents" -Force
```

---

## 🔧 STEP 5: If Docker Still Has Issues

### Reset Docker to Factory Settings

1. Right-click Docker Desktop icon
2. Click **"Troubleshoot"**
3. Click **"Reset to factory defaults"**
4. Click **"Reset"**
5. Wait for Docker to restart (5-10 minutes)
6. Try again

### Check WSL2 (If on Windows)

```powershell
# Check WSL2 is installed
wsl --list --verbose

# Should show Ubuntu or Docker Desktop
```

If WSL2 has issues:
```powershell
# Update WSL
wsl --update

# Restart WSL
wsl --shutdown

# Restart Docker Desktop
```

---

## 📊 Why Docker Hangs

Common causes:
1. **Docker daemon not fully started** - Wait longer after seeing green status
2. **WSL2 issue** - Need to restart WSL
3. **Antivirus blocking** - Temporarily disable
4. **Resource issue** - Close other heavy apps
5. **Corrupted state** - Need factory reset

---

## 🎯 Quick Decision Tree

```
Can you run "docker ps" successfully?
├─ YES → Continue with manual commands above
└─ NO → Restart Docker Desktop, wait 5 minutes, try again
    ├─ Still NO → Reset Docker to factory settings
    └─ YES → Continue with manual commands
```

---

## ✅ Success Indicators

After Docker is working:
- `docker ps` returns **instantly** (< 2 seconds)
- `docker-compose ps` shows services
- No hanging or timeout errors

---

## 🚨 Emergency Alternative

If Docker keeps having issues, we can:
1. Use local PostgreSQL instead of Docker
2. Install PostgreSQL directly on Windows
3. Or troubleshoot Docker more deeply

Let me know if you need help with this!
