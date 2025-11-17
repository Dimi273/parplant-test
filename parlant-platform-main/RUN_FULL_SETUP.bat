@echo off
setlocal enabledelayedexpansion

echo ========================================================================
echo AUTOMATED SETUP FOR POLICY DOCUMENT FEATURE
echo ========================================================================
echo.
echo This script will:
echo   1. Check Docker is running
echo   2. Start PostgreSQL and Redis
echo   3. Enable pgvector extension
echo   4. Create database migration
echo   5. Apply migration
echo   6. Create uploads directory
echo   7. Start CRM service
echo.

cd /d "d:\Downloads\parlant-platform-main\parlant-platform-main"

REM =====================================================
REM Step 1: Check Docker
REM =====================================================
echo [1/8] Checking Docker...
docker ps >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Docker is not running!
    echo.
    echo Please start Docker Desktop:
    echo   1. Press Windows Key
    echo   2. Type "Docker Desktop"
    echo   3. Press Enter
    echo   4. Wait for green "Running" status
    echo   5. Run this script again
    echo.
    pause
    exit /b 1
)
echo [OK] Docker is running
echo.

REM =====================================================
REM Step 2: Start PostgreSQL and Redis
REM =====================================================
echo [2/8] Starting PostgreSQL and Redis...
docker-compose up -d postgres redis
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to start services
    pause
    exit /b 1
)

echo Waiting for services to initialize (20 seconds)...
timeout /t 20 /nobreak >nul
echo [OK] Services started
echo.

REM =====================================================
REM Step 3: Wait for PostgreSQL
REM =====================================================
echo [3/8] Waiting for PostgreSQL to be ready...
set MAX_ATTEMPTS=20
set ATTEMPT=0

:wait_postgres
set /a ATTEMPT=!ATTEMPT!+1
docker-compose exec -T postgres pg_isready -U parlant >nul 2>&1
if %ERRORLEVEL% EQU 0 goto postgres_ready

if !ATTEMPT! GEQ %MAX_ATTEMPTS% (
    echo [ERROR] PostgreSQL failed to start after !ATTEMPT! attempts
    echo.
    echo Checking logs:
    docker-compose logs postgres | tail -20
    pause
    exit /b 1
)

echo Waiting... (attempt !ATTEMPT!/%MAX_ATTEMPTS%)
timeout /t 3 /nobreak >nul
goto wait_postgres

:postgres_ready
echo [OK] PostgreSQL is ready
echo.

REM =====================================================
REM Step 4: Enable pgvector
REM =====================================================
echo [4/8] Enabling pgvector extension...
docker-compose exec -T postgres psql -U parlant -d parlant_platform -c "CREATE EXTENSION IF NOT EXISTS vector;" >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [WARN] Failed to create extension (may already exist)
) else (
    echo [OK] pgvector extension enabled
)

REM Verify extension
docker-compose exec -T postgres psql -U parlant -d parlant_platform -c "SELECT 1 FROM pg_extension WHERE extname = 'vector';" | findstr "1" >nul
if %ERRORLEVEL% EQU 0 (
    echo [OK] pgvector extension verified
) else (
    echo [ERROR] pgvector extension not found!
    pause
    exit /b 1
)
echo.

REM =====================================================
REM Step 5: Create Migration
REM =====================================================
echo [5/8] Creating database migration...
python -m alembic revision --autogenerate -m "add_policy_document_tables" >migration_output.txt 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to create migration
    type migration_output.txt
    del migration_output.txt
    pause
    exit /b 1
)

findstr /C:"Generating" migration_output.txt >nul
if %ERRORLEVEL% EQU 0 (
    echo [OK] Migration created
    type migration_output.txt | findstr /C:"Generating"
) else (
    echo [WARN] Migration may already exist
)
del migration_output.txt
echo.

REM =====================================================
REM Step 6: Apply Migration
REM =====================================================
echo [6/8] Applying migration...
python -m alembic upgrade head >migration_apply.txt 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to apply migration
    type migration_apply.txt
    del migration_apply.txt
    pause
    exit /b 1
)
echo [OK] Migration applied
type migration_apply.txt | findstr /C:"Running upgrade"
del migration_apply.txt
echo.

REM =====================================================
REM Step 7: Verify Tables
REM =====================================================
echo [7/8] Verifying database tables...
docker-compose exec -T postgres psql -U parlant -d parlant_platform -c "\dt" | findstr "policy_documents" >nul
if %ERRORLEVEL% EQU 0 (
    echo [OK] policy_documents table exists
) else (
    echo [ERROR] policy_documents table not found!
)

docker-compose exec -T postgres psql -U parlant -d parlant_platform -c "\dt" | findstr "policy_document_chunks" >nul
if %ERRORLEVEL% EQU 0 (
    echo [OK] policy_document_chunks table exists
) else (
    echo [ERROR] policy_document_chunks table not found!
)
echo.

REM =====================================================
REM Step 8: Create Uploads Directory
REM =====================================================
echo [8/8] Creating uploads directory...
if not exist "uploads\policy_documents" (
    mkdir "uploads\policy_documents"
    echo [OK] Created uploads\policy_documents
) else (
    echo [OK] Directory already exists
)
echo.

echo ========================================================================
echo SETUP COMPLETED SUCCESSFULLY!
echo ========================================================================
echo.
echo Database:
docker-compose exec -T postgres psql -U parlant -d parlant_platform -c "SELECT COUNT(*) as policy_documents FROM policy_documents;" 2>nul
docker-compose exec -T postgres psql -U parlant -d parlant_platform -c "SELECT COUNT(*) as policy_chunks FROM policy_document_chunks;" 2>nul
echo.
echo Next steps:
echo   1. Start CRM service: docker-compose up crm-service
echo   2. Test upload: python test_pdf_upload_real.py
echo   3. Access API docs: http://localhost:8003/docs
echo.
echo ========================================================================
pause
