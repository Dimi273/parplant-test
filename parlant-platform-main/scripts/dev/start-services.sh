#!/bin/bash
# =============================================================================
# Parlant Platform - Quick Start Development Services
# =============================================================================
# Description: Quick helper to start core services for daily development
# Usage: ./scripts/dev/start-services.sh
#
# Starts:
#   - PostgreSQL
#   - Redis
#
# Author: Parlant Platform Team
# =============================================================================

set -e

# Configuration
readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

# Colors
readonly GREEN='\033[0;32m'
readonly BLUE='\033[0;34m'
readonly NC='\033[0m'

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_step() {
    echo -e "${BLUE}==>${NC} $1"
}

main() {
    cd "${PROJECT_ROOT}"

    log_step "Starting development services..."

    # Start postgres and redis
    docker-compose up -d postgres redis

    log_info "Services started ✓"
    log_info ""
    log_info "PostgreSQL: localhost:5432"
    log_info "Redis:      localhost:6379"
    log_info ""
    log_info "To view logs: docker-compose logs -f postgres redis"
    log_info "To stop: docker-compose stop"
}

main "$@"
