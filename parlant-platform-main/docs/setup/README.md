# Parlant Platform - Setup Guide

> **Quick Start:** Want to get started immediately? See [QUICKSTART.md](./QUICKSTART.md)

## Table of Contents
- [Prerequisites](#prerequisites)
- [Installation](#installation)
  - [Linux/macOS](#linuxmacos)
  - [Windows](#windows)
  - [Docker-Only Setup](#docker-only-setup)
- [Configuration](#configuration)
- [Verification](#verification)
- [Troubleshooting](#troubleshooting)
- [Development Workflow](#development-workflow)
- [Next Steps](#next-steps)

---

## Prerequisites

### Required Software
- **Docker Desktop** 20.10+ ([Download](https://www.docker.com/products/docker-desktop))
- **Python** 3.11+ ([Download](https://www.python.org/downloads/))
- **Git** ([Download](https://git-scm.com/downloads))

### System Requirements
- **RAM:** 8GB minimum (16GB recommended)
- **Disk:** 10GB free space
- **OS:** Linux (Ubuntu 20.04+), macOS (10.15+), Windows 10/11

### For Policy Document Feature
- **Poppler:** For PDF processing
  - **Linux:** `sudo apt install poppler-utils`
  - **macOS:** `brew install poppler`
  - **Windows:** Download from [poppler releases](https://github.com/oschwartz10612/poppler-windows/releases)

---

## Installation

### Linux/macOS

**One-Command Setup:**
```bash
./scripts/setup/setup.sh
```

**With Options:**
```bash
# Skip dependency installation (if already installed)
./scripts/setup/setup.sh --skip-deps

# Development mode with dev dependencies
./scripts/setup/setup.sh --dev-mode
```

**Manual Steps (if script fails):**
```bash
# 1. Clone repository (if not done)
git clone <repository-url>
cd parlant-platform-main

# 2. Create environment file
cp .env.example .env
# Edit .env with your values (especially DATABASE_URL, passwords)

# 3. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 4. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 5. Start Docker services
docker-compose up -d postgres redis

# 6. Wait for PostgreSQL (check every 2 seconds)
until docker-compose exec -T postgres pg_isready -U parlant; do
  echo "Waiting for PostgreSQL..."
  sleep 2
done

# 7. Enable pgvector extension
docker-compose exec -T postgres psql -U parlant -d parlant_platform \
  -c "CREATE EXTENSION IF NOT EXISTS vector;"

# 8. Run database migrations
python -m alembic upgrade head

# 9. Create upload directories
mkdir -p uploads/policy_documents logs data
```

---

### Windows

**PowerShell (Recommended):**
```powershell
# Run in PowerShell (not CMD)
.\scripts\setup\setup.ps1
```

**With Options:**
```powershell
# Skip dependency installation
.\scripts\setup\setup.ps1 -SkipDeps

# Development mode
.\scripts\setup\setup.ps1 -DevMode
```

**Troubleshooting PowerShell Execution Policy:**
If you get an error about execution policy:
```powershell
# Check current policy
Get-ExecutionPolicy

# Allow local scripts (run as Administrator)
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Then run setup again
.\scripts\setup\setup.ps1
```

**Manual Setup (Windows):**
See [WINDOWS.md](./WINDOWS.md) for detailed Windows-specific instructions.

---

### Docker-Only Setup

For CI/CD or containerized development:

```bash
# Build all services
docker-compose build

# Start all services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f crm-service
```

---

## Configuration

### Environment Variables

Edit `.env` file (created from `.env.example`):

```bash
# Database
DATABASE_URL=postgresql+asyncpg://parlant:your_password@localhost:5432/parlant_platform
POSTGRES_USER=parlant
POSTGRES_PASSWORD=your_secure_password  # ⚠️ CHANGE THIS!
POSTGRES_DB=parlant_platform

# Redis
REDIS_URL=redis://:your_redis_password@localhost:6379/0
REDIS_PASSWORD=your_redis_password  # ⚠️ CHANGE THIS!

# Services
CRM_SERVICE_PORT=8003
AGENT_SERVICE_PORT=8002
LOG_LEVEL=INFO
ENVIRONMENT=development

# Authentication
JWT_SECRET_KEY=your-super-secret-jwt-key  # ⚠️ CHANGE THIS!
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=30

# AI/ML (Optional - for AI features)
OPENAI_API_KEY=sk-your-openai-key  # If using OpenAI

# Policy Document Feature
PDF_UPLOAD_DIR=uploads/policy_documents
MAX_PDF_FILE_SIZE_MB=50
CHUNK_SIZE=512
CHUNK_OVERLAP=50
POLICY_EMBEDDING_MODEL_NAME=dangvantuan/vietnamese-document-embedding
POPPLER_PATH=/usr/bin  # Linux/Mac, or C:\Program Files\poppler\bin on Windows
```

**Security Best Practices:**
- ✅ Change all default passwords
- ✅ Use strong JWT secret key (min 32 characters)
- ✅ Never commit `.env` to Git (already in `.gitignore`)
- ✅ Use environment-specific `.env` files for production

### Advanced Configuration

For detailed configuration options, see:
- [ARCHITECTURE.md](../../ARCHITECTURE.md) - System architecture and scalability
- [CLAUDE.md](../../CLAUDE.md) - Development guidelines
- Service-specific configs in `services/*/config.py`

---

## Verification

### Automated Verification

**Linux/macOS:**
```bash
./scripts/setup/verify.sh
```

**Windows:**
```powershell
.\scripts\setup\verify.ps1
```

### Manual Verification

**1. Check Docker Services:**
```bash
docker-compose ps

# Expected output:
#   postgres    Up (healthy)
#   redis       Up
```

**2. Check Database:**
```bash
docker-compose exec postgres psql -U parlant -d parlant_platform -c "\dt"

# Should list tables including:
#   policy_documents
#   policy_document_chunks
#   customers
#   orders
#   products
#   (and more)
```

**3. Check pgvector Extension:**
```bash
docker-compose exec postgres psql -U parlant -d parlant_platform \
  -c "SELECT * FROM pg_extension WHERE extname = 'vector';"

# Should return 1 row
```

**4. Test API Endpoints (if services are running):**
```bash
# CRM Service
curl http://localhost:8003/health
# Expected: {"status":"healthy"}

# Agent Service
curl http://localhost:8002/health
# Expected: {"status":"healthy"}
```

**5. Test Policy Upload:**
```bash
# Activate virtual environment first
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows

# Run test script
python test_pdf_upload_real.py

# Should output: "Upload successful"
```

---

## Troubleshooting

### Common Issues

#### "Docker is not running"
**Solution:** Start Docker Desktop and wait for "Engine Running" status
- **macOS:** Check Docker icon in menu bar (whale should be static, not animated)
- **Windows:** Check system tray, ensure WSL2 is enabled
- **Linux:** `sudo systemctl start docker`

#### "Port already in use"
**Solution:** Check if services are already running
```bash
# Find process using port 5432 (PostgreSQL)
lsof -i :5432  # macOS/Linux
netstat -ano | findstr :5432  # Windows

# Stop existing PostgreSQL
brew services stop postgresql  # macOS
sudo systemctl stop postgresql  # Linux
# Or kill the process manually
```

#### "Permission denied" errors
**Solution:** Ensure Docker has access to project directory
- **macOS:** Docker Desktop → Preferences → Resources → File Sharing
- **Windows:** Docker Desktop → Settings → Resources → File Sharing
- **Linux:** Add user to docker group: `sudo usermod -aG docker $USER` (logout required)

#### "Migration failed"
```bash
# Check migration status
python -m alembic current

# If stuck, reset migrations (⚠️ WARNING: deletes data!)
docker-compose down -v  # Remove volumes
docker-compose up -d postgres
python -m alembic upgrade head
```

#### "Virtual environment not activating"
```bash
# Recreate virtual environment
rm -rf venv
python3 -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
```

#### "pgvector extension not found"
```bash
# Verify Docker image has pgvector support
docker-compose exec postgres psql -U parlant -d parlant_platform \
  -c "SELECT * FROM pg_available_extensions WHERE name = 'vector';"

# If not available, rebuild postgres image
docker-compose down
docker-compose up -d --build postgres
```

**More Issues?** See [TROUBLESHOOTING.md](./TROUBLESHOOTING.md) for comprehensive troubleshooting guide.

---

## Development Workflow

### Daily Development

```bash
# 1. Start core services (postgres, redis)
./scripts/dev/start-services.sh

# 2. Activate virtual environment
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate  # Windows

# 3. Start application services (choose one)

# Option A: Run in Docker
docker-compose up

# Option B: Run locally (for debugging)
# Terminal 1 - CRM Service
cd services/crm-service
uvicorn src.crm_service.main:app --reload --port 8003

# Terminal 2 - Agent Service
cd services/agent-service
uvicorn src.agent_service.main:app --reload --port 8002
```

**Access Points:**
- CRM Service API: http://localhost:8003/docs
- Agent Service API: http://localhost:8002/docs
- PostgreSQL: localhost:5432
- Redis: localhost:6379

### Running Tests

```bash
# Activate venv first
source venv/bin/activate

# All tests
pytest

# Specific service
pytest services/crm-service/tests/

# With coverage
pytest --cov=services/crm-service --cov-report=html

# Specific test
pytest -k test_upload_policy_document

# Verbose output
pytest -v

# Show print statements
pytest -s
```

### Code Quality

```bash
# Format code
make format

# Run linters
make lint

# Type checking
mypy services/ packages/

# All quality checks
make lint && mypy services/ packages/
```

### Database Operations

```bash
# Create new migration after model changes
python -m alembic revision --autogenerate -m "add_customer_tier_field"

# Apply migrations
python -m alembic upgrade head

# Rollback one migration
python -m alembic downgrade -1

# Check current migration
python -m alembic current

# View migration history
python -m alembic history
```

### Git Workflow

This project uses **Conventional Commits** enforced by pre-commit hooks:

```bash
# Commit format
git commit -m "type[scope]: description"

# Allowed types:
#   feat, fix, docs, style, refactor, perf, test, build, chore, ci, revert

# Examples
git commit -m "feat[api]: add policy document search endpoint"
git commit -m "fix[database]: handle null tenant_id in queries"
git commit -m "docs[setup]: update installation instructions"
git commit -m "refactor[service]: extract common database logic"
```

---

## Next Steps

### For New Developers
1. 📚 Read [ARCHITECTURE.md](../../ARCHITECTURE.md) - System design and components
2. 📖 Read [CLAUDE.md](../../CLAUDE.md) - Coding standards and conventions
3. 🎯 Review [IMPLEMENTATION_STATUS.md](../../IMPLEMENTATION_STATUS.md) - Current status and roadmap
4. 🚀 Start with a simple task from the issue tracker

### For Production Deployment
1. 🔒 Security hardening guide (coming soon)
2. 📊 Monitoring setup (Prometheus + Grafana)
3. 🌐 Nginx reverse proxy configuration
4. 🔄 CI/CD pipeline setup (GitHub Actions)
5. 📈 Performance tuning guide

### Documentation
- **API Documentation:** Auto-generated at `/docs` endpoints
- **Architecture:** [ARCHITECTURE.md](../../ARCHITECTURE.md)
- **Development Guide:** [CLAUDE.md](../../CLAUDE.md)
- **Contributing:** [CONTRIBUTING.md](../../CONTRIBUTING.md) (if exists)

---

## Getting Help

### Resources
- **Issues:** [GitHub Issues](https://github.com/your-org/parlant-platform/issues)
- **Documentation:** `docs/` folder
- **API Docs:** http://localhost:8003/docs (when running)

### Contact
- **Team Channel:** #parlant-dev (if using Slack)
- **Email:** dev@parlant.ai (if applicable)

---

**Happy Coding! 🚀**
