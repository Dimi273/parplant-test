#!/bin/bash
# Setup script for IDE terminal (Git Bash compatible)

set -e  # Exit on error

echo "========================================================================"
echo "POLICY DOCUMENT FEATURE - AUTOMATED SETUP (IDE Terminal)"
echo "========================================================================"
echo ""
echo "Terminal: Git Bash"
echo "Working directory: $(pwd)"
echo ""

cd "d:/Downloads/parlant-platform-main/parlant-platform-main" || exit 1

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# =====================================================
# Step 1: Check Docker
# =====================================================
echo -e "${YELLOW}[1/8] Checking Docker...${NC}"
if ! docker ps > /dev/null 2>&1; then
    echo -e "${RED}[ERROR] Docker is not running!${NC}"
    echo ""
    echo "Please start Docker Desktop:"
    echo "  1. Press Windows Key"
    echo "  2. Type 'Docker Desktop'"
    echo "  3. Press Enter"
    echo "  4. Wait for green 'Running' status"
    echo "  5. Run this script again"
    echo ""
    exit 1
fi
echo -e "${GREEN}[OK] Docker is running${NC}"
echo ""

# =====================================================
# Step 2: Start PostgreSQL and Redis
# =====================================================
echo -e "${YELLOW}[2/8] Starting PostgreSQL and Redis...${NC}"
docker-compose up -d postgres redis || {
    echo -e "${RED}[ERROR] Failed to start services${NC}"
    exit 1
}

echo "Waiting for services to initialize (20 seconds)..."
sleep 20
echo -e "${GREEN}[OK] Services started${NC}"
echo ""

# =====================================================
# Step 3: Wait for PostgreSQL
# =====================================================
echo -e "${YELLOW}[3/8] Waiting for PostgreSQL to be ready...${NC}"
MAX_ATTEMPTS=20
ATTEMPT=0

while [ $ATTEMPT -lt $MAX_ATTEMPTS ]; do
    ATTEMPT=$((ATTEMPT + 1))
    if docker-compose exec -T postgres pg_isready -U parlant > /dev/null 2>&1; then
        echo -e "${GREEN}[OK] PostgreSQL is ready${NC}"
        break
    fi

    if [ $ATTEMPT -ge $MAX_ATTEMPTS ]; then
        echo -e "${RED}[ERROR] PostgreSQL failed to start after $ATTEMPT attempts${NC}"
        echo "Checking logs:"
        docker-compose logs postgres | tail -20
        exit 1
    fi

    echo "Waiting... (attempt $ATTEMPT/$MAX_ATTEMPTS)"
    sleep 3
done
echo ""

# =====================================================
# Step 4: Enable pgvector
# =====================================================
echo -e "${YELLOW}[4/8] Enabling pgvector extension...${NC}"
docker-compose exec -T postgres psql -U parlant -d parlant_platform \
    -c "CREATE EXTENSION IF NOT EXISTS vector;" > /dev/null 2>&1

# Verify extension
if docker-compose exec -T postgres psql -U parlant -d parlant_platform \
    -c "SELECT 1 FROM pg_extension WHERE extname = 'vector';" | grep -q "1"; then
    echo -e "${GREEN}[OK] pgvector extension enabled${NC}"
else
    echo -e "${RED}[ERROR] pgvector extension not found!${NC}"
    exit 1
fi
echo ""

# =====================================================
# Step 5: Create Migration
# =====================================================
echo -e "${YELLOW}[5/8] Creating database migration...${NC}"
if python -m alembic revision --autogenerate -m "add_policy_document_tables" 2>&1 | tee migration_output.txt; then
    if grep -q "Generating" migration_output.txt; then
        echo -e "${GREEN}[OK] Migration created${NC}"
        grep "Generating" migration_output.txt
    else
        echo -e "${YELLOW}[WARN] Migration may already exist${NC}"
    fi
else
    echo -e "${RED}[ERROR] Failed to create migration${NC}"
    cat migration_output.txt
    rm -f migration_output.txt
    exit 1
fi
rm -f migration_output.txt
echo ""

# =====================================================
# Step 6: Apply Migration
# =====================================================
echo -e "${YELLOW}[6/8] Applying migration...${NC}"
if python -m alembic upgrade head 2>&1 | tee migration_apply.txt; then
    echo -e "${GREEN}[OK] Migration applied${NC}"
    grep "Running upgrade" migration_apply.txt || true
else
    echo -e "${RED}[ERROR] Failed to apply migration${NC}"
    cat migration_apply.txt
    rm -f migration_apply.txt
    exit 1
fi
rm -f migration_apply.txt
echo ""

# =====================================================
# Step 7: Verify Tables
# =====================================================
echo -e "${YELLOW}[7/8] Verifying database tables...${NC}"
if docker-compose exec -T postgres psql -U parlant -d parlant_platform \
    -c "\\dt" | grep -q "policy_documents"; then
    echo -e "${GREEN}[OK] policy_documents table exists${NC}"
else
    echo -e "${RED}[ERROR] policy_documents table not found!${NC}"
fi

if docker-compose exec -T postgres psql -U parlant -d parlant_platform \
    -c "\\dt" | grep -q "policy_document_chunks"; then
    echo -e "${GREEN}[OK] policy_document_chunks table exists${NC}"
else
    echo -e "${RED}[ERROR] policy_document_chunks table not found!${NC}"
fi
echo ""

# =====================================================
# Step 8: Create Uploads Directory
# =====================================================
echo -e "${YELLOW}[8/8] Creating uploads directory...${NC}"
mkdir -p "uploads/policy_documents"
echo -e "${GREEN}[OK] Created uploads/policy_documents${NC}"
echo ""

# =====================================================
# Summary
# =====================================================
echo "========================================================================"
echo "SETUP COMPLETED SUCCESSFULLY!"
echo "========================================================================"
echo ""
echo "Database status:"
docker-compose exec -T postgres psql -U parlant -d parlant_platform \
    -c "SELECT COUNT(*) as policy_documents FROM policy_documents;" 2>/dev/null || true
docker-compose exec -T postgres psql -U parlant -d parlant_platform \
    -c "SELECT COUNT(*) as policy_chunks FROM policy_document_chunks;" 2>/dev/null || true
echo ""
echo "Next steps:"
echo "  1. Start CRM service: docker-compose up crm-service"
echo "  2. Test upload: python test_pdf_upload_real.py"
echo "  3. Access API docs: http://localhost:8003/docs"
echo ""
echo "========================================================================"
