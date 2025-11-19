#Requires -Version 5.1
<#
.SYNOPSIS
    Parlant Platform - Automated Setup Script for Windows

.DESCRIPTION
    One-command setup for Windows development environment.
    Requires PowerShell 5.1+ and Docker Desktop.

.PARAMETER SkipDeps
    Skip Python dependency installation

.PARAMETER DevMode
    Setup for development (installs dev dependencies)

.EXAMPLE
    .\scripts\setup\setup.ps1
    Full setup with all dependencies

.EXAMPLE
    .\scripts\setup\setup.ps1 -SkipDeps
    Skip dependency installation

.EXAMPLE
    .\scripts\setup\setup.ps1 -DevMode
    Development mode with dev dependencies

.NOTES
    Author: Parlant Platform Team
    Requires: Docker Desktop, Python 3.11+, Git
#>

[CmdletBinding()]
param(
    [switch]$SkipDeps,
    [switch]$DevMode
)

# =============================================================================
# Strict Mode and Error Handling
# =============================================================================
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

# =============================================================================
# Configuration Constants
# =============================================================================
$SCRIPT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Path
$PROJECT_ROOT = Resolve-Path "$SCRIPT_DIR\..\.."

# Version requirements
$MIN_DOCKER_VERSION = "20.10"
$MIN_PYTHON_VERSION = "3.11"
$REQUIRED_MEMORY_GB = 8

# Timeouts
$POSTGRES_READY_TIMEOUT = 60
$POSTGRES_CHECK_INTERVAL = 2
$SERVICE_START_WAIT = 20

# =============================================================================
# Helper Functions - Logging
# =============================================================================

function Write-InfoLog {
    <#
    .SYNOPSIS
        Write informational message
    .PARAMETER Message
        Message to log
    #>
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Green
}

function Write-ErrorLog {
    <#
    .SYNOPSIS
        Write error message
    .PARAMETER Message
        Error message to log
    #>
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

function Write-WarnLog {
    <#
    .SYNOPSIS
        Write warning message
    .PARAMETER Message
        Warning message to log
    #>
    param([string]$Message)
    Write-Host "[WARN] $Message" -ForegroundColor Yellow
}

function Write-StepLog {
    <#
    .SYNOPSIS
        Write step header
    .PARAMETER Message
        Step description
    #>
    param([string]$Message)
    Write-Host "==> $Message" -ForegroundColor Blue
}

# =============================================================================
# System Requirements Checks
# =============================================================================

function Test-SystemMemory {
    <#
    .SYNOPSIS
        Check available system memory
    .OUTPUTS
        Boolean indicating if memory is sufficient
    #>
    Write-StepLog "Checking system memory..."

    $computerSystem = Get-CimInstance Win32_ComputerSystem
    $totalMemoryGB = [math]::Round($computerSystem.TotalPhysicalMemory / 1GB, 2)

    if ($totalMemoryGB -lt $REQUIRED_MEMORY_GB) {
        Write-WarnLog "Low memory: ${totalMemoryGB}GB (recommended: ${REQUIRED_MEMORY_GB}GB)"
        Write-WarnLog "Setup will continue but performance may be affected"
    }
    else {
        Write-InfoLog "Memory: ${totalMemoryGB}GB ✓"
    }

    return $true
}

function Test-DockerInstallation {
    <#
    .SYNOPSIS
        Check Docker installation and version
    .OUTPUTS
        Boolean indicating if Docker is available
    #>
    Write-StepLog "Checking Docker..."

    # Check if docker command exists
    try {
        $dockerVersion = docker version --format '{{.Server.Version}}' 2>$null
        if ($LASTEXITCODE -ne 0) {
            throw "Docker not running"
        }

        Write-InfoLog "Docker: v$dockerVersion ✓"
    }
    catch {
        Write-ErrorLog "Docker is not running or not installed"
        Write-ErrorLog "Please install Docker Desktop: https://www.docker.com/products/docker-desktop"
        return $false
    }

    # Check docker-compose
    try {
        $composeVersion = docker-compose version --short 2>$null
        Write-InfoLog "docker-compose: $composeVersion ✓"
    }
    catch {
        Write-WarnLog "docker-compose not found, using 'docker compose' plugin"
    }

    return $true
}

function Test-PythonInstallation {
    <#
    .SYNOPSIS
        Check Python installation and version
    .OUTPUTS
        Boolean indicating if Python >= 3.11 is available
    #>
    Write-StepLog "Checking Python..."

    try {
        $pythonVersion = python --version 2>&1 | Select-String -Pattern "(\d+\.\d+\.\d+)" | ForEach-Object { $_.Matches.Groups[1].Value }

        if (-not $pythonVersion) {
            throw "Python not found"
        }

        $versionParts = $pythonVersion.Split('.')
        $major = [int]$versionParts[0]
        $minor = [int]$versionParts[1]

        if ($major -lt 3 -or ($major -eq 3 -and $minor -lt 11)) {
            Write-ErrorLog "Python $pythonVersion is too old"
            Write-ErrorLog "Required: Python 3.11+"
            return $false
        }

        Write-InfoLog "Python: $pythonVersion ✓"
    }
    catch {
        Write-ErrorLog "Python not found. Please install Python 3.11+:"
        Write-ErrorLog "  https://www.python.org/downloads/"
        return $false
    }

    # Check pip
    try {
        $pipVersion = python -m pip --version | Select-String -Pattern "(\d+\.\d+\.\d+)" | ForEach-Object { $_.Matches.Groups[1].Value }
        Write-InfoLog "pip: $pipVersion ✓"
    }
    catch {
        Write-WarnLog "pip not found, will attempt to install"
    }

    return $true
}

function Test-SystemRequirements {
    <#
    .SYNOPSIS
        Run all system requirement checks
    .OUTPUTS
        Boolean indicating if all checks passed
    #>
    Write-InfoLog "=========================================="
    Write-InfoLog "Checking System Requirements"
    Write-InfoLog "=========================================="
    Write-Host ""

    $allPassed = $true

    if (-not (Test-SystemMemory)) { $allPassed = $false }
    if (-not (Test-DockerInstallation)) { $allPassed = $false }
    if (-not (Test-PythonInstallation)) { $allPassed = $false }

    if ($allPassed) {
        Write-Host ""
        Write-InfoLog "All system requirements satisfied ✓"
        Write-Host ""
    }

    return $allPassed
}

# =============================================================================
# Environment Setup
# =============================================================================

function Initialize-Environment {
    <#
    .SYNOPSIS
        Setup .env file from template
    #>
    Write-StepLog "Setting up environment configuration..."

    Set-Location $PROJECT_ROOT

    $envFile = Join-Path $PROJECT_ROOT ".env"
    $envExample = Join-Path $PROJECT_ROOT ".env.example"

    if (Test-Path $envFile) {
        Write-InfoLog ".env file already exists ✓"
    }
    elseif (Test-Path $envExample) {
        Copy-Item $envExample $envFile
        Write-InfoLog "Created .env from .env.example ✓"
        Write-WarnLog "Please review .env and update passwords if needed"
    }
    else {
        Write-WarnLog ".env.example not found, skipping .env creation"
    }
}

# =============================================================================
# Python Dependencies
# =============================================================================

function New-VirtualEnvironment {
    <#
    .SYNOPSIS
        Create Python virtual environment if needed
    .OUTPUTS
        Boolean indicating success
    #>
    Write-StepLog "Setting up Python virtual environment..."

    Set-Location $PROJECT_ROOT

    $venvDir = Join-Path $PROJECT_ROOT "venv"

    if (Test-Path $venvDir) {
        Write-InfoLog "Virtual environment already exists ✓"
    }
    else {
        Write-InfoLog "Creating virtual environment..."
        python -m venv $venvDir

        if ($LASTEXITCODE -ne 0) {
            Write-ErrorLog "Failed to create virtual environment"
            return $false
        }

        Write-InfoLog "Virtual environment created ✓"
    }

    return $true
}

function Install-PythonDependencies {
    <#
    .SYNOPSIS
        Install Python dependencies
    .PARAMETER Mode
        "dev" for development dependencies, empty for production
    .OUTPUTS
        Boolean indicating success
    #>
    param([string]$Mode = "")

    Write-StepLog "Installing Python dependencies..."

    Set-Location $PROJECT_ROOT

    # Activate virtual environment
    $activateScript = Join-Path $PROJECT_ROOT "venv\Scripts\Activate.ps1"

    if (-not (Test-Path $activateScript)) {
        Write-ErrorLog "Virtual environment activation script not found"
        return $false
    }

    & $activateScript

    # Upgrade pip
    Write-InfoLog "Upgrading pip..."
    python -m pip install --upgrade pip --quiet

    if ($LASTEXITCODE -ne 0) {
        Write-ErrorLog "Failed to upgrade pip"
        return $false
    }

    # Install requirements
    $requirementsFile = Join-Path $PROJECT_ROOT "requirements.txt"

    if (Test-Path $requirementsFile) {
        Write-InfoLog "Installing requirements.txt..."
        pip install -r $requirementsFile --quiet

        if ($LASTEXITCODE -ne 0) {
            Write-ErrorLog "Failed to install requirements.txt"
            return $false
        }

        Write-InfoLog "Dependencies installed ✓"
    }
    else {
        Write-WarnLog "requirements.txt not found, skipping"
    }

    # Install dev dependencies if in dev mode
    if ($Mode -eq "dev") {
        $devRequirements = Join-Path $PROJECT_ROOT "requirements-dev.txt"

        if (Test-Path $devRequirements) {
            Write-InfoLog "Installing dev dependencies..."
            pip install -r $devRequirements --quiet

            if ($LASTEXITCODE -ne 0) {
                Write-WarnLog "Failed to install dev dependencies"
            }
        }
    }

    return $true
}

# =============================================================================
# Docker Services
# =============================================================================

function Start-DockerServices {
    <#
    .SYNOPSIS
        Start Docker services (postgres, redis)
    .OUTPUTS
        Boolean indicating success
    #>
    Write-StepLog "Starting Docker services..."

    Set-Location $PROJECT_ROOT

    $composeFile = Join-Path $PROJECT_ROOT "docker-compose.yml"

    if (-not (Test-Path $composeFile)) {
        Write-ErrorLog "docker-compose.yml not found at $composeFile"
        return $false
    }

    Write-InfoLog "Starting PostgreSQL and Redis..."
    docker-compose up -d postgres redis

    if ($LASTEXITCODE -ne 0) {
        Write-ErrorLog "Failed to start Docker services"
        return $false
    }

    Write-InfoLog "Docker services started ✓"
    Write-InfoLog "Waiting ${SERVICE_START_WAIT}s for services to initialize..."
    Start-Sleep -Seconds $SERVICE_START_WAIT

    return $true
}

function Wait-ForPostgres {
    <#
    .SYNOPSIS
        Wait for PostgreSQL to be ready
    .OUTPUTS
        Boolean indicating if PostgreSQL is ready
    #>
    Write-StepLog "Waiting for PostgreSQL to be ready..."

    Set-Location $PROJECT_ROOT

    $elapsed = 0
    $maxWait = $POSTGRES_READY_TIMEOUT

    while ($elapsed -lt $maxWait) {
        try {
            docker-compose exec -T postgres pg_isready -U parlant 2>$null

            if ($LASTEXITCODE -eq 0) {
                Write-InfoLog "PostgreSQL is ready ✓"
                return $true
            }
        }
        catch {
            # Continue waiting
        }

        Start-Sleep -Seconds $POSTGRES_CHECK_INTERVAL
        $elapsed += $POSTGRES_CHECK_INTERVAL

        if ($elapsed % 10 -eq 0) {
            Write-InfoLog "Still waiting... ($elapsed/${maxWait}s)"
        }
    }

    Write-ErrorLog "PostgreSQL failed to start within ${maxWait}s"
    Write-ErrorLog "Check logs with: docker-compose logs postgres"
    return $false
}

# =============================================================================
# Database Setup
# =============================================================================

function Enable-PgVector {
    <#
    .SYNOPSIS
        Enable pgvector extension in PostgreSQL
    .OUTPUTS
        Boolean indicating success
    #>
    Write-StepLog "Enabling pgvector extension..."

    Set-Location $PROJECT_ROOT

    docker-compose exec -T postgres psql -U parlant -d parlant_platform `
        -c "CREATE EXTENSION IF NOT EXISTS vector;" 2>$null

    # Verify extension
    $result = docker-compose exec -T postgres psql -U parlant -d parlant_platform `
        -t -c "SELECT COUNT(*) FROM pg_extension WHERE extname = 'vector';" 2>$null

    $extensionCount = ($result -replace '\s', '')

    if ($extensionCount -eq "1") {
        Write-InfoLog "pgvector extension enabled ✓"
        return $true
    }
    else {
        Write-ErrorLog "pgvector extension not found after installation"
        return $false
    }
}

function Invoke-DatabaseMigrations {
    <#
    .SYNOPSIS
        Run database migrations using Alembic
    .OUTPUTS
        Boolean indicating success
    #>
    Write-StepLog "Running database migrations..."

    Set-Location $PROJECT_ROOT

    # Activate virtual environment
    $activateScript = Join-Path $PROJECT_ROOT "venv\Scripts\Activate.ps1"
    & $activateScript

    Write-InfoLog "Applying Alembic migrations..."
    python -m alembic upgrade head

    if ($LASTEXITCODE -ne 0) {
        Write-ErrorLog "Migration failed"
        return $false
    }

    Write-InfoLog "Database migrations completed ✓"
    return $true
}

# =============================================================================
# Directory Creation
# =============================================================================

function New-RequiredDirectories {
    <#
    .SYNOPSIS
        Create required application directories
    #>
    Write-StepLog "Creating required directories..."

    Set-Location $PROJECT_ROOT

    $directories = @(
        "uploads\policy_documents",
        "logs",
        "data"
    )

    foreach ($dir in $directories) {
        $fullPath = Join-Path $PROJECT_ROOT $dir

        if (-not (Test-Path $fullPath)) {
            New-Item -ItemType Directory -Path $fullPath -Force | Out-Null
        }

        Write-InfoLog "Created $dir\ ✓"
    }
}

# =============================================================================
# Verification
# =============================================================================

function Test-Setup {
    <#
    .SYNOPSIS
        Run post-setup verification
    #>
    Write-StepLog "Verifying setup..."

    $verifyScript = Join-Path $SCRIPT_DIR "verify.ps1"

    if (Test-Path $verifyScript) {
        & $verifyScript

        if ($LASTEXITCODE -ne 0) {
            Write-WarnLog "Verification script failed (non-fatal)"
        }
    }
    else {
        Write-WarnLog "Verification script not found at $verifyScript"

        # Manual verification
        Write-InfoLog "Performing manual verification..."

        $postgresRunning = docker-compose ps postgres 2>$null | Select-String "Up"
        $redisRunning = docker-compose ps redis 2>$null | Select-String "Up"

        if ($postgresRunning) {
            Write-InfoLog "PostgreSQL container: Running ✓"
        }
        else {
            Write-ErrorLog "PostgreSQL container: Not running ✗"
        }

        if ($redisRunning) {
            Write-InfoLog "Redis container: Running ✓"
        }
        else {
            Write-ErrorLog "Redis container: Not running ✗"
        }
    }
}

# =============================================================================
# Main Execution
# =============================================================================

function Main {
    <#
    .SYNOPSIS
        Main setup function
    #>

    # Print banner
    Write-Host ""
    Write-InfoLog "=========================================="
    Write-InfoLog "   Parlant Platform - Automated Setup"
    Write-InfoLog "=========================================="
    Write-Host ""

    # System requirements
    if (-not (Test-SystemRequirements)) {
        exit 1
    }

    # Environment setup
    Initialize-Environment

    # Python setup
    if (-not $SkipDeps) {
        if (-not (New-VirtualEnvironment)) {
            exit 1
        }

        $installMode = ""
        if ($DevMode) {
            $installMode = "dev"
            Write-InfoLog "Development mode enabled"
        }

        if (-not (Install-PythonDependencies -Mode $installMode)) {
            exit 1
        }
    }
    else {
        Write-InfoLog "Skipping dependency installation (--SkipDeps)"
    }

    # Docker services
    if (-not (Start-DockerServices)) {
        exit 1
    }

    if (-not (Wait-ForPostgres)) {
        exit 1
    }

    # Database setup
    if (-not (Enable-PgVector)) {
        exit 1
    }

    if (-not (Invoke-DatabaseMigrations)) {
        exit 1
    }

    # Create directories
    New-RequiredDirectories

    # Verification
    Test-Setup

    # Success message
    Write-Host ""
    Write-InfoLog "=========================================="
    Write-InfoLog "   Setup Complete! 🎉"
    Write-InfoLog "=========================================="
    Write-Host ""
    Write-InfoLog "Next steps:"
    Write-InfoLog "  1. Activate venv:"
    Write-InfoLog "     venv\Scripts\Activate.ps1"
    Write-Host ""
    Write-InfoLog "  2. Start all services:"
    Write-InfoLog "     docker-compose up"
    Write-Host ""
    Write-InfoLog "  3. Access API documentation:"
    Write-InfoLog "     Agent Service: http://localhost:8002/docs"
    Write-InfoLog "     CRM Service:   http://localhost:8003/docs"
    Write-Host ""
    Write-InfoLog "For development, you can use:"
    Write-InfoLog "  make dev        # Start dev services"
    Write-InfoLog "  make test       # Run tests"
    Write-InfoLog "  make lint       # Run linters"
    Write-Host ""
}

# Execute main function
Main
