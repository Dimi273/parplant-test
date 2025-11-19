# Windows Setup Guide

Detailed setup instructions for Windows 10/11 developers.

## Prerequisites

### Required Software
1. **Windows 10/11** (64-bit)
2. **WSL2** (Windows Subsystem for Linux 2)
3. **Docker Desktop for Windows**
4. **Python 3.11+**
5. **Git for Windows**
6. **PowerShell 5.1+** (comes with Windows)

---

## Step-by-Step Installation

### 1. Enable WSL2

**PowerShell (Run as Administrator):**
```powershell
# Enable WSL
dism.exe /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart

# Enable Virtual Machine Platform
dism.exe /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart

# Restart computer
Restart-Computer
```

**After restart:**
```powershell
# Download and install WSL2 kernel update
# https://aka.ms/wsl2kernel

# Set WSL2 as default
wsl --set-default-version 2

# Install Ubuntu (recommended)
wsl --install -d Ubuntu-22.04

# Verify WSL2
wsl -l -v
```

---

### 2. Install Docker Desktop

**Download:**
- Go to https://www.docker.com/products/docker-desktop
- Download "Docker Desktop for Windows"

**Installation:**
1. Run installer
2. Ensure "Use WSL 2 instead of Hyper-V" is checked
3. Complete installation
4. Restart computer

**Configuration:**
1. Open Docker Desktop
2. Go to Settings → General
3. ✅ Check "Use the WSL 2 based engine"
4. Go to Settings → Resources → WSL Integration
5. ✅ Enable integration with Ubuntu distro
6. Apply & Restart

**Verify:**
```powershell
docker --version
docker-compose --version
docker ps
```

---

### 3. Install Python 3.11+

**Download:**
- Visit https://www.python.org/downloads/
- Download Python 3.11 or later (64-bit)

**Installation:**
1. Run installer
2. ✅ Check "Add Python to PATH"
3. Click "Install Now"

**Verify:**
```powershell
python --version
# Should show: Python 3.11.x

pip --version
```

---

### 4. Install Git

**Download:**
- Visit https://git-scm.com/download/win
- Download latest version

**Installation:**
1. Run installer
2. Use defaults (or customize as needed)
3. Recommended: Select "Git from the command line and also from 3rd-party software"

**Configure:**
```powershell
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"

# Configure line endings for cross-platform compatibility
git config --global core.autocrlf true
```

---

### 5. Install Poppler (For PDF Processing)

**Option A: Using Chocolatey (Recommended)**
```powershell
# Install Chocolatey first (if not installed)
# Visit: https://chocolatey.org/install

# Install Poppler
choco install poppler
```

**Option B: Manual Installation**
1. Download from https://github.com/oschwartz10612/poppler-windows/releases
2. Extract to `C:\Program Files\poppler`
3. Add to PATH:
   ```powershell
   # Add to System PATH (Run as Administrator)
   $oldPath = [Environment]::GetEnvironmentVariable('Path', 'Machine')
   $newPath = "$oldPath;C:\Program Files\poppler\Library\bin"
   [Environment]::SetEnvironmentVariable('Path', $newPath, 'Machine')
   ```

**Verify:**
```powershell
pdftoppm -v
```

---

## Setup Parlant Platform

### Automated Setup (Recommended)

```powershell
# 1. Clone repository
git clone <repository-url>
cd parlant-platform-main

# 2. Run automated setup
.\scripts\setup\setup.ps1

# Wait for completion (5-10 minutes)
```

---

### Manual Setup

If automated setup fails, follow these steps:

**1. Create .env file:**
```powershell
# Copy template
Copy-Item .env.example .env

# Edit .env (use notepad or VS Code)
notepad .env

# Update these critical values:
# - POSTGRES_PASSWORD
# - REDIS_PASSWORD
# - JWT_SECRET_KEY
# - POPPLER_PATH=C:\Program Files\poppler\Library\bin
```

**2. Create virtual environment:**
```powershell
# Create venv
python -m venv venv

# Activate venv
venv\Scripts\Activate.ps1

# If execution policy error, run:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Upgrade pip
python -m pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt
```

**3. Start Docker services:**
```powershell
# Start PostgreSQL and Redis
docker-compose up -d postgres redis

# Wait for PostgreSQL (check every 5 seconds)
while ($true) {
    $ready = docker-compose exec -T postgres pg_isready -U parlant 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "PostgreSQL is ready!"
        break
    }
    Write-Host "Waiting for PostgreSQL..."
    Start-Sleep -Seconds 5
}
```

**4. Setup database:**
```powershell
# Enable pgvector
docker-compose exec -T postgres psql -U parlant -d parlant_platform `
  -c "CREATE EXTENSION IF NOT EXISTS vector;"

# Run migrations
python -m alembic upgrade head

# Verify tables
docker-compose exec postgres psql -U parlant -d parlant_platform -c "\dt"
```

**5. Create directories:**
```powershell
New-Item -ItemType Directory -Path uploads\policy_documents -Force
New-Item -ItemType Directory -Path logs -Force
New-Item -ItemType Directory -Path data -Force
```

---

## Development Workflow (Windows)

### Daily Development

**PowerShell:**
```powershell
# Start services
docker-compose up

# In another terminal - activate venv
venv\Scripts\Activate.ps1

# Run tests
pytest

# Format code
black .
isort .

# Run linters
pylint services/ packages/
```

---

## Windows-Specific Issues

### PowerShell Execution Policy

**Problem:**
```
.\setup.ps1 : File cannot be loaded because running scripts is disabled
```

**Solution:**
```powershell
# Check current policy
Get-ExecutionPolicy

# Allow scripts (CurrentUser scope)
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Or bypass for single execution
PowerShell -ExecutionPolicy Bypass -File .\scripts\setup\setup.ps1
```

---

### WSL2 Not Enabled

**Problem:**
```
Docker Desktop requires WSL 2
```

**Solution:**
See [Step 1: Enable WSL2](#1-enable-wsl2) above

---

### Path Length Issues

**Problem:**
```
Error: The file name is too long
```

**Solution:**

**Enable long paths (Windows 10 1607+):**

**Option A: Registry (Run as Administrator)**
```powershell
# Enable long paths
New-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" `
  -Name "LongPathsEnabled" -Value 1 -PropertyType DWORD -Force

# Restart computer
Restart-Computer
```

**Option B: Group Policy**
1. Run `gpedit.msc`
2. Navigate to: Computer Configuration → Administrative Templates → System → Filesystem
3. Enable "Enable Win32 long paths"
4. Restart computer

---

### Line Ending Issues

**Problem:**
```
bash: '\r': command not found
```

**Solution:**

**Configure Git:**
```powershell
git config --global core.autocrlf true
```

**Fix existing files:**
```powershell
# Install dos2unix (via Chocolatey)
choco install dos2unix

# Fix files
dos2unix scripts/setup/setup.sh
dos2unix scripts/setup/verify.sh
```

**Or use WSL:**
```powershell
# Enter WSL
wsl

# Fix files
dos2unix /mnt/c/path/to/project/scripts/setup/*.sh
```

---

### Docker Volume Mount Issues

**Problem:**
```
Error: Cannot create container for service: invalid mount config
```

**Solution:**

**1. Check Docker file sharing:**
- Docker Desktop → Settings → Resources → File Sharing
- Add project directory: `C:\Users\YourName\Projects`

**2. Use WSL path:**

Instead of Windows path in docker-compose.yml:
```yaml
# ❌ Windows path
volumes:
  - C:\Users\YourName\project:/app

# ✅ WSL path
volumes:
  - /mnt/c/Users/YourName/project:/app
```

---

### Port Already in Use

**Problem:**
```
Error: Port 5432 is already allocated
```

**Solution:**

```powershell
# Find process using port
netstat -ano | findstr :5432

# Kill process (replace PID)
taskkill /PID <PID> /F

# Or stop PostgreSQL Windows service
Stop-Service postgresql-x64-14

# Disable PostgreSQL Windows service (if exists)
Set-Service postgresql-x64-14 -StartupType Disabled
```

---

## IDE Setup (VS Code)

### Recommended Extensions
- **Python** by Microsoft
- **Pylance** by Microsoft
- **Docker** by Microsoft
- **Remote - WSL** by Microsoft (for WSL development)
- **GitLens** by GitKraken

### Configure Python Interpreter

1. Open Command Palette (`Ctrl+Shift+P`)
2. Select "Python: Select Interpreter"
3. Choose `.\venv\Scripts\python.exe`

### Configure Terminal

Add to `.vscode/settings.json`:
```json
{
  "terminal.integrated.defaultProfile.windows": "PowerShell",
  "python.defaultInterpreterPath": "${workspaceFolder}\\venv\\Scripts\\python.exe",
  "python.linting.enabled": true,
  "python.linting.pylintEnabled": true,
  "python.formatting.provider": "black"
}
```

---

## Performance Tips

### Optimize Docker Desktop

1. Settings → Resources → Advanced
2. Set appropriate limits:
   - **CPUs:** 4 (or half of your cores)
   - **Memory:** 8GB (minimum)
   - **Swap:** 2GB
   - **Disk:** 60GB

### Use WSL2 for Development

**Workflow:**
```powershell
# Clone repo in WSL filesystem (faster)
wsl
cd ~
git clone <repo-url>
cd parlant-platform-main

# Use WSL for development
code .  # Opens VS Code with WSL Remote extension
```

**Benefits:**
- ✅ 2-5x faster file I/O
- ✅ Native Linux environment
- ✅ Better Docker performance

---

## Next Steps

- ✅ Read [main setup guide](./README.md)
- ✅ Check [TROUBLESHOOTING.md](./TROUBLESHOOTING.md) for common issues
- ✅ Review [ARCHITECTURE.md](../../ARCHITECTURE.md)
- ✅ Start coding!

---

**Last Updated:** 2025-01-20
