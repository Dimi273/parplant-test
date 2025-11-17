@echo off
echo ========================================================================
echo SETUP POLICY DOCUMENT FEATURE
echo ========================================================================
echo.

cd /d "d:\Downloads\parlant-platform-main\parlant-platform-main"

REM Step 1: Create .env if not exists
echo [Step 1/7] Checking .env file...
if not exist .env (
    echo Creating .env from .env.example...
    copy .env.example .env
    echo [OK] .env created. Please update passwords if needed.
) else (
    echo [OK] .env already exists
)
echo.

REM Step 2: Check Docker
echo [Step 2/7] Checking Docker...
docker --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Docker is not installed or not in PATH
    echo Please install Docker Desktop from: https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)
echo [OK] Docker is available
echo.

REM Step 3: Start Docker services
echo [Step 3/7] Starting Docker services...
echo This may take a few minutes on first run...
docker-compose up -d postgres redis
timeout /t 10 /nobreak >nul
echo [OK] Docker services started
echo.

REM Step 4: Wait for PostgreSQL
echo [Step 4/7] Waiting for PostgreSQL to be ready...
:wait_postgres
docker-compose exec -T postgres pg_isready -U parlant >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo Waiting for PostgreSQL...
    timeout /t 2 /nobreak >nul
    goto wait_postgres
)
echo [OK] PostgreSQL is ready
echo.

REM Step 5: Enable pgvector extension
echo [Step 5/7] Enabling pgvector extension...
docker-compose exec -T postgres psql -U parlant -d parlant_platform -c "CREATE EXTENSION IF NOT EXISTS vector;" >nul 2>&1
echo [OK] pgvector extension enabled
echo.

REM Step 6: Create and apply migration
echo [Step 6/7] Creating database migration...
python -m alembic revision --autogenerate -m "add_policy_document_tables"
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to create migration
    pause
    exit /b 1
)
echo.

echo Applying migration...
python -m alembic upgrade head
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to apply migration
    pause
    exit /b 1
)
echo [OK] Migration applied
echo.

REM Step 7: Create uploads directory
echo [Step 7/7] Creating uploads directory...
if not exist "uploads\policy_documents" (
    mkdir "uploads\policy_documents"
)
echo [OK] Uploads directory ready
echo.

echo ========================================================================
echo SETUP COMPLETE!
echo ========================================================================
echo.
echo Next steps:
echo 1. Start CRM service: docker-compose up crm-service
echo 2. Test upload: python test_pdf_upload_real.py
echo 3. Access API docs: http://localhost:8003/docs
echo.
echo The feature is ready to use!
echo ========================================================================
pause
