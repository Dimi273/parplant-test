#!/bin/bash
# =============================================================================
# Parlant Platform - Setup Verification Script
# =============================================================================
# Description: Verifies that the development environment is correctly set up
# Usage: ./scripts/setup/verify.sh
#
# Checks:
#   - Docker containers are running
#   - PostgreSQL is accessible
#   - Database tables exist
#   - pgvector extension is enabled
#   - Required directories exist
#   - Virtual environment is configured
#
# Author: Parlant Platform Team
# =============================================================================

set -e  # Exit on error
set -u  # Error on undefined variables

# =============================================================================
# Configuration
# =============================================================================
readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

# Color codes
readonly RED='\033[0;31m'
readonly GREEN='\033[0;32m'
readonly YELLOW='\033[1;33m'
readonly BLUE='\033[0;34m'
readonly NC='\033[0m'

# Counters
PASSED=0
FAILED=0
WARNINGS=0

# =============================================================================
# Helper Functions
# =============================================================================

log_pass() {
    echo -e "${GREEN}[PASS]${NC} $1"
    ((PASSED++))
}

log_fail() {
    echo -e "${RED}[FAIL]${NC} $1"
    ((FAILED++))
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
    ((WARNINGS++))
}

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

# =============================================================================
# Verification Checks
# =============================================================================

##
# Check if Docker is running
##
check_docker_running() {
    log_info "Checking Docker..."

    if docker ps &> /dev/null; then
        log_pass "Docker daemon is running"
        return 0
    else
        log_fail "Docker daemon is not running"
        return 1
    fi
}

##
# Check Docker containers
##
check_docker_containers() {
    log_info "Checking Docker containers..."

    cd "${PROJECT_ROOT}"

    # Check PostgreSQL
    if docker-compose ps postgres 2>/dev/null | grep -q "Up"; then
        log_pass "PostgreSQL container is running"
    else
        log_fail "PostgreSQL container is not running"
        log_info "  Start with: docker-compose up -d postgres"
    fi

    # Check Redis
    if docker-compose ps redis 2>/dev/null | grep -q "Up"; then
        log_pass "Redis container is running"
    else
        log_fail "Redis container is not running"
        log_info "  Start with: docker-compose up -d redis"
    fi
}

##
# Check PostgreSQL accessibility
##
check_postgres_accessible() {
    log_info "Checking PostgreSQL accessibility..."

    cd "${PROJECT_ROOT}"

    if docker-compose exec -T postgres pg_isready -U parlant &> /dev/null; then
        log_pass "PostgreSQL is accessible"
        return 0
    else
        log_fail "PostgreSQL is not accessible"
        log_info "  Check logs with: docker-compose logs postgres"
        return 1
    fi
}

##
# Check pgvector extension
##
check_pgvector_extension() {
    log_info "Checking pgvector extension..."

    cd "${PROJECT_ROOT}"

    local result
    result=$(docker-compose exec -T postgres psql -U parlant -d parlant_platform \
        -t -c "SELECT COUNT(*) FROM pg_extension WHERE extname = 'vector';" 2>/dev/null | tr -d ' ')

    if [[ "${result}" == "1" ]]; then
        log_pass "pgvector extension is enabled"
        return 0
    else
        log_fail "pgvector extension is not enabled"
        log_info "  Enable with: docker-compose exec postgres psql -U parlant -d parlant_platform -c 'CREATE EXTENSION vector;'"
        return 1
    fi
}

##
# Check database tables
##
check_database_tables() {
    log_info "Checking database tables..."

    cd "${PROJECT_ROOT}"

    local tables
    tables=$(docker-compose exec -T postgres psql -U parlant -d parlant_platform \
        -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';" 2>/dev/null | tr -d ' ')

    if [[ "${tables}" -gt 0 ]]; then
        log_pass "Database has ${tables} tables"

        # Check for policy tables (if migrations have been run)
        if docker-compose exec -T postgres psql -U parlant -d parlant_platform \
            -t -c "\dt" 2>/dev/null | grep -q "policy_documents"; then
            log_pass "Policy document tables exist"
        else
            log_warn "Policy document tables not found (migration may not have run)"
        fi
    else
        log_fail "No tables found in database"
        log_info "  Run migrations with: python -m alembic upgrade head"
    fi
}

##
# Check required directories
##
check_directories() {
    log_info "Checking required directories..."

    local dirs=(
        "uploads/policy_documents"
        "logs"
        "venv"
    )

    for dir in "${dirs[@]}"; do
        if [[ -d "${PROJECT_ROOT}/${dir}" ]]; then
            log_pass "Directory exists: ${dir}/"
        else
            log_fail "Directory missing: ${dir}/"
            log_info "  Create with: mkdir -p ${dir}"
        fi
    done
}

##
# Check virtual environment
##
check_virtual_environment() {
    log_info "Checking Python virtual environment..."

    if [[ -d "${PROJECT_ROOT}/venv" ]]; then
        log_pass "Virtual environment exists"

        # Check if venv has packages installed
        if [[ -f "${PROJECT_ROOT}/venv/bin/activate" ]]; then
            # shellcheck disable=SC1091
            source "${PROJECT_ROOT}/venv/bin/activate"

            if python -c "import fastapi" 2>/dev/null; then
                log_pass "Dependencies are installed (fastapi found)"
            else
                log_warn "Dependencies may not be installed"
                log_info "  Install with: pip install -r requirements.txt"
            fi

            deactivate 2>/dev/null || true
        fi
    else
        log_fail "Virtual environment not found"
        log_info "  Create with: python3 -m venv venv"
    fi
}

##
# Check .env file
##
check_env_file() {
    log_info "Checking environment configuration..."

    if [[ -f "${PROJECT_ROOT}/.env" ]]; then
        log_pass ".env file exists"

        # Check for critical variables
        if grep -q "DATABASE_URL" "${PROJECT_ROOT}/.env" 2>/dev/null; then
            log_pass "DATABASE_URL is configured"
        else
            log_warn "DATABASE_URL not found in .env"
        fi
    else
        log_warn ".env file not found"
        log_info "  Create from template: cp .env.example .env"
    fi
}

##
# Check API endpoints (if services are running)
##
check_api_endpoints() {
    log_info "Checking API endpoints..."

    # Check if CRM service is accessible
    if curl -s http://localhost:8003/health &> /dev/null; then
        log_pass "CRM Service is accessible at http://localhost:8003"
    else
        log_warn "CRM Service not accessible (may not be running)"
        log_info "  Start with: docker-compose up crm-service"
    fi

    # Check if Agent service is accessible
    if curl -s http://localhost:8002/health &> /dev/null; then
        log_pass "Agent Service is accessible at http://localhost:8002"
    else
        log_warn "Agent Service not accessible (may not be running)"
        log_info "  Start with: docker-compose up agent-service"
    fi
}

# =============================================================================
# Main Execution
# =============================================================================

main() {
    echo ""
    log_info "==========================================="
    log_info "   Parlant Platform - Setup Verification"
    log_info "==========================================="
    echo ""

    # Run all checks
    check_docker_running
    check_docker_containers
    check_postgres_accessible
    check_pgvector_extension
    check_database_tables
    check_directories
    check_virtual_environment
    check_env_file
    check_api_endpoints

    # Summary
    echo ""
    log_info "==========================================="
    log_info "Verification Summary"
    log_info "==========================================="
    log_pass "Passed: ${PASSED}"

    if [[ ${FAILED} -gt 0 ]]; then
        log_fail "Failed: ${FAILED}"
    fi

    if [[ ${WARNINGS} -gt 0 ]]; then
        log_warn "Warnings: ${WARNINGS}"
    fi

    echo ""

    # Exit code
    if [[ ${FAILED} -gt 0 ]]; then
        log_info "Verification FAILED - please fix the issues above"
        exit 1
    elif [[ ${WARNINGS} -gt 0 ]]; then
        log_info "Verification PASSED with warnings"
        exit 0
    else
        log_info "Verification PASSED - all checks successful! ✓"
        exit 0
    fi
}

main "$@"
