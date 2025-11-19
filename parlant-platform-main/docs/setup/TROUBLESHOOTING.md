# Troubleshooting Guide

Comprehensive solutions for common setup and development issues.

## Table of Contents
- [Docker Issues](#docker-issues)
- [Database Issues](#database-issues)
- [Python Issues](#python-issues)
- [Networking Issues](#networking-issues)
- [Permission Issues](#permission-issues)
- [Migration Issues](#migration-issues)
- [Service-Specific Issues](#service-specific-issues)

---

## Docker Issues

### Docker Daemon Not Running

**Symptoms:**
```
Error: Cannot connect to the Docker daemon
```

**Solutions:**

**macOS:**
1. Open Docker Desktop from Applications
2. Wait for whale icon to stop animating (menu bar)
3. Check status: "Docker Desktop is running"

**Windows:**
1. Open Docker Desktop from Start menu
2. Ensure WSL2 is enabled and updated
3. Check system tray for Docker whale icon
4. If stuck, restart Docker Desktop

**Linux:**
```bash
# Check Docker service
sudo systemctl status docker

# Start Docker service
sudo systemctl start docker

# Enable Docker on boot
sudo systemctl enable docker
```

---

### Port Already in Use

**Symptoms:**
```
Error: port is already allocated
ERROR: for postgres  Cannot start service postgres: driver failed
```

**Solutions:**

**Find and kill conflicting process:**

**macOS/Linux:**
```bash
# Find process using port 5432 (PostgreSQL)
lsof -i :5432

# Kill process
kill -9 <PID>

# Or stop service
brew services stop postgresql  # macOS
sudo systemctl stop postgresql  # Linux
```

**Windows:**
```powershell
# Find process
netstat -ano | findstr :5432

# Kill process (replace PID)
taskkill /PID <PID> /F

# Or stop PostgreSQL service
Stop-Service postgresql-x64-14
```

**Alternative - Change ports:**

Edit `docker-compose.yml`:
```yaml
postgres:
  ports:
    - "5433:5432"  # Use different host port
```

---

### Docker Out of Disk Space

**Symptoms:**
```
Error: no space left on device
```

**Solutions:**

```bash
# Remove unused containers, images, volumes
docker system prune -a --volumes

# Check disk usage
docker system df

# Remove specific volumes
docker volume ls
docker volume rm <volume_name>
```

**Increase Docker disk space (macOS/Windows):**
1. Docker Desktop → Settings → Resources → Disk
2. Increase "Disk image size"
3. Apply & Restart

---

### Container Keeps Restarting

**Symptoms:**
```
postgres       Restarting (1) 2 seconds ago
```

**Solutions:**

```bash
# Check container logs
docker-compose logs postgres

# Common causes:
# 1. Data corruption - remove volume
docker-compose down -v
docker-compose up -d postgres

# 2. Configuration error - check docker-compose.yml
# 3. Permission issues - check folder permissions
```

---

## Database Issues

### PostgreSQL Connection Refused

**Symptoms:**
```
sqlalchemy.exc.OperationalError: could not connect to server
Connection refused
```

**Solutions:**

**1. Check PostgreSQL is running:**
```bash
docker-compose ps postgres
# Should show "Up" status
```

**2. Wait for PostgreSQL to be ready:**
```bash
# PostgreSQL needs time to initialize
docker-compose exec -T postgres pg_isready -U parlant

# If "not ready", wait 10-30 seconds
```

**3. Check DATABASE_URL in .env:**
```bash
# Correct format:
DATABASE_URL=postgresql+asyncpg://parlant:password@localhost:5432/parlant_platform

# Common mistakes:
# ❌ Wrong protocol: postgresql:// (missing +asyncpg)
# ❌ Wrong host: 127.0.0.1 (use localhost)
# ❌ Wrong port: 5433 (should be 5432)
```

---

### pgvector Extension Not Found

**Symptoms:**
```
ERROR:  extension "vector" is not available
```

**Solutions:**

**1. Verify Docker image has pgvector:**
```bash
# Check PostgreSQL image version
docker-compose exec postgres psql -U parlant -c "SELECT version();"

# Check available extensions
docker-compose exec postgres psql -U parlant -d parlant_platform \
  -c "SELECT * FROM pg_available_extensions WHERE name = 'vector';"
```

**2. Rebuild PostgreSQL with pgvector:**

Update `docker-compose.yml`:
```yaml
postgres:
  image: ankane/pgvector:latest  # Use image with pgvector pre-installed
```

```bash
# Rebuild
docker-compose down
docker-compose up -d --build postgres
```

**3. Enable extension manually:**
```bash
docker-compose exec postgres psql -U parlant -d parlant_platform \
  -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

---

### Database Tables Not Found

**Symptoms:**
```
ProgrammingError: relation "policy_documents" does not exist
```

**Solutions:**

**1. Run migrations:**
```bash
# Activate venv
source venv/bin/activate

# Apply migrations
python -m alembic upgrade head

# Check applied migrations
python -m alembic current
```

**2. Verify tables exist:**
```bash
docker-compose exec postgres psql -U parlant -d parlant_platform -c "\dt"
```

**3. If migrations failed, check logs:**
```bash
python -m alembic upgrade head --sql > migration.sql
cat migration.sql  # Review SQL
```

---

## Python Issues

### Virtual Environment Not Activating

**Symptoms:**
```
venv/bin/activate: No such file or directory
```

**Solutions:**

**Linux/macOS:**
```bash
# Recreate virtual environment
rm -rf venv
python3 -m venv venv
source venv/bin/activate

# Verify activation
which python
# Should show: /path/to/project/venv/bin/python
```

**Windows:**
```powershell
# Recreate virtual environment
Remove-Item -Recurse -Force venv
python -m venv venv
venv\Scripts\Activate.ps1

# Verify activation
Get-Command python
# Should show venv path
```

---

### Module Not Found

**Symptoms:**
```
ModuleNotFoundError: No module named 'fastapi'
ImportError: cannot import name 'PolicyDocument'
```

**Solutions:**

**1. Ensure virtual environment is activated:**
```bash
# Check Python location
which python  # macOS/Linux
Get-Command python  # Windows

# Should be in venv/ directory
```

**2. Reinstall dependencies:**
```bash
pip install --upgrade pip
pip install -r requirements.txt

# For development
pip install -r requirements-dev.txt
```

**3. Check PYTHONPATH:**
```bash
# Add project root to PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"  # Linux/macOS

# Windows
$env:PYTHONPATH = "$env:PYTHONPATH;$PWD"
```

---

### Python Version Mismatch

**Symptoms:**
```
SyntaxError: invalid syntax (Python 3.9 features used but 3.8 installed)
```

**Solutions:**

**Check Python version:**
```bash
python3 --version
# Required: 3.11+
```

**Install Python 3.11+:**
- **macOS:** `brew install python@3.11`
- **Linux:** `sudo apt install python3.11`
- **Windows:** Download from python.org

**Use specific Python version:**
```bash
python3.11 -m venv venv
source venv/bin/activate
```

---

## Networking Issues

### API Endpoints Not Accessible

**Symptoms:**
```
curl: (7) Failed to connect to localhost port 8003
```

**Solutions:**

**1. Check services are running:**
```bash
docker-compose ps

# Should show:
# crm-service       Up   0.0.0.0:8003->8000/tcp
# agent-service     Up   0.0.0.0:8002->8000/tcp
```

**2. Check service logs:**
```bash
docker-compose logs crm-service

# Look for errors like:
# - Port already in use
# - Module import errors
# - Database connection errors
```

**3. Verify port mapping:**

Edit `docker-compose.yml`:
```yaml
crm-service:
  ports:
    - "8003:8000"  # Host:Container
```

**4. Check firewall:**
```bash
# macOS/Linux - allow ports
sudo ufw allow 8003  # Linux

# Windows - check Windows Firewall settings
```

---

### CORS Errors in Browser

**Symptoms:**
```
Access to fetch at 'http://localhost:8003' from origin 'http://localhost:3000' has been blocked by CORS
```

**Solutions:**

**Update CORS settings in .env:**
```bash
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8000,http://localhost:8003
```

**Or in service code (`services/crm-service/src/crm_service/main.py`):**
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Add your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## Permission Issues

### Permission Denied (Docker)

**Symptoms:**
```
Permission denied while trying to connect to the Docker daemon socket
```

**Solutions:**

**Linux:**
```bash
# Add user to docker group
sudo usermod -aG docker $USER

# Logout and login again
# Or use newgrp
newgrp docker

# Verify
docker ps
```

**macOS/Windows:**
- Ensure Docker Desktop is running with proper permissions
- Restart Docker Desktop

---

### Cannot Write to uploads/ Directory

**Symptoms:**
```
PermissionError: [Errno 13] Permission denied: 'uploads/policy_documents/file.pdf'
```

**Solutions:**

```bash
# Fix permissions
chmod -R 755 uploads/
chown -R $(whoami) uploads/

# Or recreate directory
rm -rf uploads
mkdir -p uploads/policy_documents logs data
```

---

## Migration Issues

### Migration Conflict

**Symptoms:**
```
alembic.util.exc.CommandError: Multiple head revisions are present
```

**Solutions:**

```bash
# View branches
python -m alembic branches

# Merge branches
python -m alembic merge heads -m "merge conflicting migrations"

# Apply merged migration
python -m alembic upgrade head
```

---

### Migration Detects No Changes

**Symptoms:**
```
INFO  [alembic.autogenerate.compare] Detected no changes
```

**Solutions:**

**1. Ensure models are imported:**

Check `alembic/env.py`:
```python
# Import all models
from parlant_platform_common.database.models import *
```

**2. Force migration creation:**
```bash
python -m alembic revision -m "manual_migration"
# Then edit the generated migration file manually
```

**3. Check database is empty:**
```bash
docker-compose exec postgres psql -U parlant -d parlant_platform -c "\dt"
```

---

### Rollback Failed

**Symptoms:**
```
sqlalchemy.exc.OperationalError: relation "table_name" does not exist
```

**Solutions:**

**Nuclear option (⚠️ DELETES ALL DATA):**
```bash
# Stop services
docker-compose down

# Remove volumes
docker volume rm parlant-platform-main_postgres_data

# Start fresh
docker-compose up -d postgres
python -m alembic upgrade head
```

---

## Service-Specific Issues

### Policy Document Upload Fails

**Symptoms:**
```
Failed to upload document: File too large
```

**Solutions:**

**1. Check file size limit in .env:**
```bash
MAX_PDF_FILE_SIZE_MB=50  # Increase if needed
```

**2. Check Poppler installation:**
```bash
# Linux
which pdftoppm

# macOS
which pdftoppm

# Windows
where pdftoppm

# If not found, install Poppler (see README.md)
```

**3. Check disk space:**
```bash
df -h uploads/policy_documents
```

---

### Embedding Generation Fails

**Symptoms:**
```
RuntimeError: Model failed to load
InsufficientMemoryError: 2.5GB available, 4.0GB required
```

**Solutions:**

**1. Increase system memory:**
- Close other applications
- Allocate more RAM to Docker (Settings → Resources)

**2. Use smaller batch size:**

Edit `.env`:
```bash
EMBEDDING_BATCH_SIZE=16  # Reduce from 32
```

**3. Use CPU instead of GPU:**
```python
# In embedding_service.py
model = SentenceTransformer(model_name, device="cpu")
```

---

## Still Having Issues?

### Gather Debug Information

```bash
# System info
uname -a  # Linux/macOS
systeminfo  # Windows

# Docker info
docker version
docker-compose version
docker system df

# Python info
python --version
pip list

# Service logs
docker-compose logs --tail=100 > debug-logs.txt

# Database status
docker-compose exec postgres psql -U parlant -d parlant_platform \
  -c "SELECT * FROM alembic_version;"
```

### Get Help

1. **Check Existing Issues:** [GitHub Issues](https://github.com/your-org/parlant-platform/issues)
2. **Create New Issue:** Provide debug information above
3. **Team Channel:** #parlant-dev (Slack)
4. **Email:** dev@parlant.ai

---

**Last Updated:** 2025-01-20
