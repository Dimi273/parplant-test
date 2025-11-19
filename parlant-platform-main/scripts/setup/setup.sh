#!/bin/bash
# =============================================================================
# Parlant Platform - Automated Setup Script
# =============================================================================
# Description: One-command setup for Linux/macOS development environment
# Usage: ./scripts/setup/setup.sh [OPTIONS]
# Options:
#   --skip-deps         Skip Python dependency installation
#   --dev-mode          Setup for development (installs dev dependencies)
#   --help              Show this help message
#
# Requirements:
#   - Docker 20.10+
#   - Python 3.11+
#   - Git
#
# Author: Parlant Platform Team
# =============================================================================

set -e  # Exit immediately on error
set -u  # Error on undefined variables
set -o pipefail  # Catch errors in pipes

# =============================================================================
# Configuration Constants
# =============================================================================
readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

# Version requirements
readonly MIN_DOCKER_VERSION="20.10"
readonly MIN_PYTHON_VERSION="3.11"
readonly MIN_PYTHON_MINOR="11"
readonly REQUIRED_MEMORY_GB=8

# Timeouts and retries
readonly POSTGRES_READY_TIMEOUT=60
readonly POSTGRES_CHECK_INTERVAL=2
readonly SERVICE_START_WAIT=20

# Docker compose file
readonly COMPOSE_FILE="${PROJECT_ROOT}/docker-compose.yml"

# Color codes for output
readonly RED='\033[0;31m'
readonly GREEN='\033[0;32m'
readonly YELLOW='\033[1;33m'
readonly BLUE='\033[0;34m'
readonly NC='\033[0m' # No Color

# =============================================================================
# Helper Functions - Logging
# =============================================================================

##
# Log an informational message
# Arguments:
#   $1 - Message to log
##
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

##
# Log an error message to stderr
# Arguments:
#   $1 - Error message to log
##
log_error() {
    echo -e "${RED}[ERROR]${NC} $1" >&2
}

##
# Log a warning message
# Arguments:
#   $1 - Warning message to log
##
log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

##
# Log a step header
# Arguments:
#   $1 - Step description
##
log_step() {
    echo -e "${BLUE}==>${NC} $1"
}

##
# Display script usage
##
show_usage() {
    cat << EOF
Parlant Platform Setup Script

Usage: $0 [OPTIONS]

Options:
    --skip-deps     Skip Python dependency installation
    --dev-mode      Setup for development (installs dev dependencies)
    --help          Show this help message

Examples:
    # Full setup
    $0

    # Skip dependency installation (if already installed)
    $0 --skip-deps

    # Development mode with dev dependencies
    $0 --dev-mode

EOF
}

# =============================================================================
# System Requirement Checks
# =============================================================================

##
# Check if running on supported OS
# Returns:
#   0 if supported, 1 otherwise
##
check_os() {
    log_step "Checking operating system..."

    local os_name
    os_name="$(uname -s)"

    case "${os_name}" in
        Linux*)
            log_info "OS: Linux ✓"
            return 0
            ;;
        Darwin*)
            log_info "OS: macOS ✓"
            return 0
            ;;
        *)
            log_error "Unsupported OS: ${os_name}"
            log_error "This script supports Linux and macOS only"
            return 1
            ;;
    esac
}

##
# Check available system memory
# Returns:
#   0 if sufficient memory, 1 otherwise
##
check_memory() {
    log_step "Checking system memory..."

    local available_gb

    if [[ "$(uname -s)" == "Darwin" ]]; then
        # macOS
        available_gb=$(($(sysctl -n hw.memsize) / 1024 / 1024 / 1024))
    else
        # Linux
        available_gb=$(($(grep MemTotal /proc/meminfo | awk '{print $2}') / 1024 / 1024))
    fi

    if [[ ${available_gb} -lt ${REQUIRED_MEMORY_GB} ]]; then
        log_warn "Low memory: ${available_gb}GB (recommended: ${REQUIRED_MEMORY_GB}GB)"
        log_warn "Setup will continue but performance may be affected"
    else
        log_info "Memory: ${available_gb}GB ✓"
    fi

    return 0
}

##
# Check Docker installation and version
# Returns:
#   0 if Docker is installed and running, 1 otherwise
##
check_docker() {
    log_step "Checking Docker..."

    if ! command -v docker &> /dev/null; then
        log_error "Docker not found. Please install Docker Desktop:"
        log_error "  macOS: https://docs.docker.com/desktop/install/mac-install/"
        log_error "  Linux: https://docs.docker.com/engine/install/"
        return 1
    fi

    # Check if Docker daemon is running
    if ! docker ps &> /dev/null; then
        log_error "Docker daemon is not running"
        log_error "Please start Docker Desktop and try again"
        return 1
    fi

    # Check Docker version
    local docker_version
    docker_version=$(docker version --format '{{.Server.Version}}' 2>/dev/null || echo "0.0.0")
    log_info "Docker: v${docker_version} ✓"

    # Check docker-compose
    if ! command -v docker-compose &> /dev/null; then
        log_warn "docker-compose not found, using 'docker compose' plugin"
    else
        log_info "docker-compose: $(docker-compose version --short) ✓"
    fi

    return 0
}

##
# Check Python installation and version
# Returns:
#   0 if Python >= 3.11 is installed, 1 otherwise
##
check_python() {
    log_step "Checking Python..."

    if ! command -v python3 &> /dev/null; then
        log_error "Python 3 not found. Please install Python 3.11+:"
        log_error "  https://www.python.org/downloads/"
        return 1
    fi

    # Get Python version
    local python_version
    python_version=$(python3 --version 2>&1 | awk '{print $2}')
    local python_major
    python_major=$(echo "${python_version}" | cut -d. -f1)
    local python_minor
    python_minor=$(echo "${python_version}" | cut -d. -f2)

    if [[ ${python_major} -lt 3 ]] || [[ ${python_major} -eq 3 && ${python_minor} -lt ${MIN_PYTHON_MINOR} ]]; then
        log_error "Python ${python_version} is too old"
        log_error "Required: Python ${MIN_PYTHON_VERSION}+"
        return 1
    fi

    log_info "Python: ${python_version} ✓"

    # Check pip
    if ! python3 -m pip --version &> /dev/null; then
        log_warn "pip not found, will attempt to install"
    else
        log_info "pip: $(python3 -m pip --version | awk '{print $2}') ✓"
    fi

    return 0
}

##
# Run all system requirement checks
# Returns:
#   0 if all checks pass, 1 otherwise
##
check_system_requirements() {
    log_info "=========================================="
    log_info "Checking System Requirements"
    log_info "=========================================="
    echo ""

    check_os || return 1
    check_memory || return 1
    check_docker || return 1
    check_python || return 1

    echo ""
    log_info "All system requirements satisfied ✓"
    echo ""

    return 0
}

# =============================================================================
# Environment Setup
# =============================================================================

##
# Setup environment file (.env) from template
# Returns:
#   0 on success
##
setup_environment() {
    log_step "Setting up environment configuration..."

    cd "${PROJECT_ROOT}"

    local env_file="${PROJECT_ROOT}/.env"
    local env_example="${PROJECT_ROOT}/.env.example"

    if [[ -f "${env_file}" ]]; then
        log_info ".env file already exists ✓"
    elif [[ -f "${env_example}" ]]; then
        cp "${env_example}" "${env_file}"
        log_info "Created .env from .env.example ✓"
        log_warn "Please review .env and update passwords if needed"
    else
        log_warn ".env.example not found, skipping .env creation"
    fi

    return 0
}

# =============================================================================
# Python Dependencies
# =============================================================================

##
# Create Python virtual environment if needed
# Returns:
#   0 on success, 1 on failure
##
create_venv() {
    log_step "Setting up Python virtual environment..."

    cd "${PROJECT_ROOT}"

    local venv_dir="${PROJECT_ROOT}/venv"

    if [[ -d "${venv_dir}" ]]; then
        log_info "Virtual environment already exists ✓"
    else
        log_info "Creating virtual environment..."
        python3 -m venv "${venv_dir}" || {
            log_error "Failed to create virtual environment"
            return 1
        }
        log_info "Virtual environment created ✓"
    fi

    return 0
}

##
# Install Python dependencies
# Arguments:
#   $1 - "dev" for development dependencies, empty for production
# Returns:
#   0 on success, 1 on failure
##
install_dependencies() {
    local mode="${1:-}"

    log_step "Installing Python dependencies..."

    cd "${PROJECT_ROOT}"

    # Activate virtual environment
    # shellcheck disable=SC1091
    source "${PROJECT_ROOT}/venv/bin/activate" || {
        log_error "Failed to activate virtual environment"
        return 1
    }

    # Upgrade pip
    log_info "Upgrading pip..."
    python3 -m pip install --upgrade pip --quiet || {
        log_error "Failed to upgrade pip"
        return 1
    }

    # Install dependencies
    if [[ -f "${PROJECT_ROOT}/requirements.txt" ]]; then
        log_info "Installing requirements.txt..."
        pip install -r "${PROJECT_ROOT}/requirements.txt" --quiet || {
            log_error "Failed to install requirements.txt"
            return 1
        }
        log_info "Dependencies installed ✓"
    else
        log_warn "requirements.txt not found, skipping"
    fi

    # Install dev dependencies if in dev mode
    if [[ "${mode}" == "dev" ]] && [[ -f "${PROJECT_ROOT}/requirements-dev.txt" ]]; then
        log_info "Installing dev dependencies..."
        pip install -r "${PROJECT_ROOT}/requirements-dev.txt" --quiet || {
            log_warn "Failed to install dev dependencies"
        }
    fi

    return 0
}

# =============================================================================
# Docker Services
# =============================================================================

##
# Start Docker services (postgres, redis)
# Returns:
#   0 on success, 1 on failure
##
start_docker_services() {
    log_step "Starting Docker services..."

    cd "${PROJECT_ROOT}"

    if [[ ! -f "${COMPOSE_FILE}" ]]; then
        log_error "docker-compose.yml not found at ${COMPOSE_FILE}"
        return 1
    fi

    # Start postgres and redis
    log_info "Starting PostgreSQL and Redis..."
    docker-compose up -d postgres redis || {
        log_error "Failed to start Docker services"
        return 1
    }

    log_info "Docker services started ✓"
    log_info "Waiting ${SERVICE_START_WAIT}s for services to initialize..."
    sleep "${SERVICE_START_WAIT}"

    return 0
}

##
# Wait for PostgreSQL to be ready
# Returns:
#   0 if PostgreSQL is ready, 1 on timeout
##
wait_for_postgres() {
    log_step "Waiting for PostgreSQL to be ready..."

    cd "${PROJECT_ROOT}"

    local elapsed=0
    local max_wait=${POSTGRES_READY_TIMEOUT}

    while [[ ${elapsed} -lt ${max_wait} ]]; do
        if docker-compose exec -T postgres pg_isready -U parlant &> /dev/null; then
            log_info "PostgreSQL is ready ✓"
            return 0
        fi

        sleep "${POSTGRES_CHECK_INTERVAL}"
        elapsed=$((elapsed + POSTGRES_CHECK_INTERVAL))

        if [[ $((elapsed % 10)) -eq 0 ]]; then
            log_info "Still waiting... (${elapsed}/${max_wait}s)"
        fi
    done

    log_error "PostgreSQL failed to start within ${max_wait}s"
    log_error "Check logs with: docker-compose logs postgres"
    return 1
}

# =============================================================================
# Database Setup
# =============================================================================

##
# Enable pgvector extension in PostgreSQL
# Returns:
#   0 on success, 1 on failure
##
enable_pgvector() {
    log_step "Enabling pgvector extension..."

    cd "${PROJECT_ROOT}"

    docker-compose exec -T postgres psql -U parlant -d parlant_platform \
        -c "CREATE EXTENSION IF NOT EXISTS vector;" &> /dev/null || {
        log_warn "Failed to enable pgvector (may already exist)"
    }

    # Verify extension
    local extension_exists
    extension_exists=$(docker-compose exec -T postgres psql -U parlant -d parlant_platform \
        -t -c "SELECT COUNT(*) FROM pg_extension WHERE extname = 'vector';" 2>/dev/null | tr -d ' ')

    if [[ "${extension_exists}" == "1" ]]; then
        log_info "pgvector extension enabled ✓"
        return 0
    else
        log_error "pgvector extension not found after installation"
        return 1
    fi
}

##
# Run database migrations using Alembic
# Returns:
#   0 on success, 1 on failure
##
run_migrations() {
    log_step "Running database migrations..."

    cd "${PROJECT_ROOT}"

    # Activate virtual environment
    # shellcheck disable=SC1091
    source "${PROJECT_ROOT}/venv/bin/activate" || {
        log_error "Failed to activate virtual environment"
        return 1
    }

    # Run migrations
    log_info "Applying Alembic migrations..."
    python -m alembic upgrade head || {
        log_error "Migration failed"
        return 1
    }

    log_info "Database migrations completed ✓"

    return 0
}

# =============================================================================
# Directory Creation
# =============================================================================

##
# Create required application directories
# Returns:
#   0 on success
##
create_directories() {
    log_step "Creating required directories..."

    cd "${PROJECT_ROOT}"

    local dirs=(
        "uploads/policy_documents"
        "logs"
        "data"
    )

    for dir in "${dirs[@]}"; do
        mkdir -p "${PROJECT_ROOT}/${dir}"
        log_info "Created ${dir}/ ✓"
    done

    return 0
}

# =============================================================================
# Verification
# =============================================================================

##
# Run post-setup verification
# Returns:
#   0 if verification passes, 1 otherwise
##
verify_setup() {
    log_step "Verifying setup..."

    local verify_script="${SCRIPT_DIR}/verify.sh"

    if [[ -f "${verify_script}" ]]; then
        bash "${verify_script}" || {
            log_warn "Verification script failed (non-fatal)"
        }
    else
        log_warn "Verification script not found at ${verify_script}"

        # Manual verification
        log_info "Performing manual verification..."

        # Check Docker containers
        if docker-compose ps postgres | grep -q "Up"; then
            log_info "PostgreSQL container: Running ✓"
        else
            log_error "PostgreSQL container: Not running ✗"
        fi

        if docker-compose ps redis | grep -q "Up"; then
            log_info "Redis container: Running ✓"
        else
            log_error "Redis container: Not running ✗"
        fi
    fi

    return 0
}

# =============================================================================
# Main Execution Flow
# =============================================================================

##
# Main setup function
# Arguments:
#   All command-line arguments
# Returns:
#   0 on success, 1 on failure
##
main() {
    # Parse command-line arguments
    local skip_deps=false
    local dev_mode=false

    while [[ $# -gt 0 ]]; do
        case "$1" in
            --skip-deps)
                skip_deps=true
                shift
                ;;
            --dev-mode)
                dev_mode=true
                shift
                ;;
            --help|-h)
                show_usage
                exit 0
                ;;
            *)
                log_error "Unknown option: $1"
                show_usage
                exit 1
                ;;
        esac
    done

    # Print banner
    echo ""
    log_info "=========================================="
    log_info "   Parlant Platform - Automated Setup"
    log_info "=========================================="
    echo ""

    # System requirements
    check_system_requirements || exit 1

    # Environment setup
    setup_environment || exit 1

    # Python setup
    if [[ "${skip_deps}" == false ]]; then
        create_venv || exit 1

        local install_mode=""
        if [[ "${dev_mode}" == true ]]; then
            install_mode="dev"
            log_info "Development mode enabled"
        fi

        install_dependencies "${install_mode}" || exit 1
    else
        log_info "Skipping dependency installation (--skip-deps)"
    fi

    # Docker services
    start_docker_services || exit 1
    wait_for_postgres || exit 1

    # Database setup
    enable_pgvector || exit 1
    run_migrations || exit 1

    # Create directories
    create_directories || exit 1

    # Verification
    verify_setup || log_warn "Verification had issues (non-fatal)"

    # Success message
    echo ""
    log_info "=========================================="
    log_info "   Setup Complete! 🎉"
    log_info "=========================================="
    echo ""
    log_info "Next steps:"
    log_info "  1. Activate venv:"
    log_info "     source venv/bin/activate"
    echo ""
    log_info "  2. Start all services:"
    log_info "     docker-compose up"
    echo ""
    log_info "  3. Access API documentation:"
    log_info "     Agent Service: http://localhost:8002/docs"
    log_info "     CRM Service:   http://localhost:8003/docs"
    echo ""
    log_info "For development, you can use:"
    log_info "  make dev        # Start dev services"
    log_info "  make test       # Run tests"
    log_info "  make lint       # Run linters"
    echo ""

    return 0
}

# Execute main function with all script arguments
main "$@"
