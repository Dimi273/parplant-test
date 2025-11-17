# PowerShell Setup Script for Policy Document Feature
# Run this in PowerShell terminal

Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host "POLICY DOCUMENT FEATURE - AUTOMATED SETUP (PowerShell)" -ForegroundColor Cyan
Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host ""

Set-Location "D:\Downloads\parlant-platform-main\parlant-platform-main"

# =====================================================
# Step 1: Check Docker
# =====================================================
Write-Host "[1/8] Checking Docker..." -ForegroundColor Yellow
try {
    docker ps *>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] Docker is running" -ForegroundColor Green
    } else {
        throw "Docker command failed"
    }
} catch {
    Write-Host "[ERROR] Docker is not running!" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please start Docker Desktop and wait for 'Running' status" -ForegroundColor Yellow
    Write-Host "Press any key to exit..."
    $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
    exit 1
}
Write-Host ""

# =====================================================
# Step 2: Start PostgreSQL and Redis
# =====================================================
Write-Host "[2/8] Starting PostgreSQL and Redis..." -ForegroundColor Yellow
docker-compose up -d postgres redis
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Failed to start services" -ForegroundColor Red
    exit 1
}

Write-Host "Waiting for services to initialize (20 seconds)..." -ForegroundColor Cyan
Start-Sleep -Seconds 20
Write-Host "[OK] Services started" -ForegroundColor Green
Write-Host ""

# =====================================================
# Step 3: Wait for PostgreSQL
# =====================================================
Write-Host "[3/8] Waiting for PostgreSQL to be ready..." -ForegroundColor Yellow
$maxAttempts = 20
$attempt = 0
$ready = $false

while ($attempt -lt $maxAttempts) {
    $attempt++

    try {
        docker-compose exec -T postgres pg_isready -U parlant *>$null
        if ($LASTEXITCODE -eq 0) {
            Write-Host "[OK] PostgreSQL is ready" -ForegroundColor Green
            $ready = $true
            break
        }
    } catch {
        # Continue waiting
    }

    Write-Host "Waiting... (attempt $attempt/$maxAttempts)" -ForegroundColor Cyan
    Start-Sleep -Seconds 3
}

if (-not $ready) {
    Write-Host "[ERROR] PostgreSQL failed to start after $maxAttempts attempts" -ForegroundColor Red
    Write-Host "Checking logs:" -ForegroundColor Yellow
    docker-compose logs postgres | Select-Object -Last 20
    exit 1
}
Write-Host ""

# =====================================================
# Step 4: Enable pgvector
# =====================================================
Write-Host "[4/8] Enabling pgvector extension..." -ForegroundColor Yellow
docker-compose exec -T postgres psql -U parlant -d parlant_platform -c "CREATE EXTENSION IF NOT EXISTS vector;" *>$null

# Verify extension
$result = docker-compose exec -T postgres psql -U parlant -d parlant_platform -c "SELECT 1 FROM pg_extension WHERE extname = 'vector';" 2>$null | Select-String "1"
if ($result) {
    Write-Host "[OK] pgvector extension enabled" -ForegroundColor Green
} else {
    Write-Host "[ERROR] pgvector extension not found!" -ForegroundColor Red
    exit 1
}
Write-Host ""

# =====================================================
# Step 5: Create Migration
# =====================================================
Write-Host "[5/8] Creating database migration..." -ForegroundColor Yellow
$migrationOutput = python -m alembic revision --autogenerate -m "add_policy_document_tables" 2>&1
if ($LASTEXITCODE -eq 0) {
    if ($migrationOutput -match "Generating") {
        Write-Host "[OK] Migration created" -ForegroundColor Green
        $migrationOutput | Select-String "Generating"
    } else {
        Write-Host "[WARN] Migration may already exist" -ForegroundColor Yellow
    }
} else {
    Write-Host "[ERROR] Failed to create migration" -ForegroundColor Red
    Write-Host $migrationOutput
    exit 1
}
Write-Host ""

# =====================================================
# Step 6: Apply Migration
# =====================================================
Write-Host "[6/8] Applying migration..." -ForegroundColor Yellow
$applyOutput = python -m alembic upgrade head 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "[OK] Migration applied" -ForegroundColor Green
    $applyOutput | Select-String "Running upgrade"
} else {
    Write-Host "[ERROR] Failed to apply migration" -ForegroundColor Red
    Write-Host $applyOutput
    exit 1
}
Write-Host ""

# =====================================================
# Step 7: Verify Tables
# =====================================================
Write-Host "[7/8] Verifying database tables..." -ForegroundColor Yellow
$tables = docker-compose exec -T postgres psql -U parlant -d parlant_platform -c "\dt" 2>$null

if ($tables -match "policy_documents") {
    Write-Host "[OK] policy_documents table exists" -ForegroundColor Green
} else {
    Write-Host "[ERROR] policy_documents table not found!" -ForegroundColor Red
}

if ($tables -match "policy_document_chunks") {
    Write-Host "[OK] policy_document_chunks table exists" -ForegroundColor Green
} else {
    Write-Host "[ERROR] policy_document_chunks table not found!" -ForegroundColor Red
}
Write-Host ""

# =====================================================
# Step 8: Create Uploads Directory
# =====================================================
Write-Host "[8/8] Creating uploads directory..." -ForegroundColor Yellow
if (-not (Test-Path "uploads\policy_documents")) {
    New-Item -ItemType Directory -Path "uploads\policy_documents" -Force | Out-Null
    Write-Host "[OK] Created uploads\policy_documents" -ForegroundColor Green
} else {
    Write-Host "[OK] Directory already exists" -ForegroundColor Green
}
Write-Host ""

# =====================================================
# Summary
# =====================================================
Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host "SETUP COMPLETED SUCCESSFULLY!" -ForegroundColor Green
Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Database status:" -ForegroundColor Yellow
docker-compose exec -T postgres psql -U parlant -d parlant_platform -c "SELECT COUNT(*) as policy_documents FROM policy_documents;" 2>$null
docker-compose exec -T postgres psql -U parlant -d parlant_platform -c "SELECT COUNT(*) as policy_chunks FROM policy_document_chunks;" 2>$null
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Start CRM service: docker-compose up crm-service" -ForegroundColor White
Write-Host "  2. Test upload: python test_pdf_upload_real.py" -ForegroundColor White
Write-Host "  3. Access API docs: http://localhost:8003/docs" -ForegroundColor White
Write-Host ""
Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host "Press any key to exit..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
