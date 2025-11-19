# Quick Start (< 5 minutes)

> **TL;DR:** Get Parlant Platform running in under 5 minutes

## Prerequisites
- ✅ Docker Desktop running
- ✅ Python 3.11+
- ✅ Git

---

## Setup

### macOS/Linux
```bash
# Clone and setup
git clone <repository-url>
cd parlant-platform-main

# One-command setup
./scripts/setup/setup.sh

# Start services
docker-compose up
```

### Windows
```powershell
# Clone and setup
git clone <repository-url>
cd parlant-platform-main

# One-command setup
.\scripts\setup\setup.ps1

# Start services
docker-compose up
```

---

## Verify

```bash
# Check health endpoints
curl http://localhost:8003/health  # CRM Service
curl http://localhost:8002/health  # Agent Service

# Expected: {"status":"healthy"}
```

---

## Test Policy Upload

```bash
# Activate virtual environment
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate  # Windows

# Run test
python test_pdf_upload_real.py
```

---

## Done! 🎉

**Access Points:**
- CRM Service API: http://localhost:8003/docs
- Agent Service API: http://localhost:8002/docs

**Next Steps:**
- Read [setup README](./README.md) for detailed documentation
- Check [ARCHITECTURE.md](../../ARCHITECTURE.md) to understand the system
- Review [CLAUDE.md](../../CLAUDE.md) for coding standards

---

## Quick Commands

```bash
# Stop services
docker-compose stop

# View logs
docker-compose logs -f

# Reset database (⚠️ deletes data!)
docker-compose down -v
./scripts/setup/setup.sh

# Run tests
pytest

# Format code
make format

# Run linters
make lint
```

---

**Having Issues?** See [TROUBLESHOOTING.md](./TROUBLESHOOTING.md)
