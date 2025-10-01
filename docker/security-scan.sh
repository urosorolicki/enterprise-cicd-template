#!/bin/bash

# =============================================================================
# Enterprise Container Security Scanning Script
# Comprehensive security scanning for Docker containers and images
# =============================================================================

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
SCAN_RESULTS_DIR="${PROJECT_ROOT}/security-scan-results"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
SCAN_REPORT="${SCAN_RESULTS_DIR}/security_scan_${TIMESTAMP}.json"
HTML_REPORT="${SCAN_RESULTS_DIR}/security_scan_${TIMESTAMP}.html"

# Default values
IMAGE_NAME=""
DOCKERFILE_PATH=""
SCAN_TYPE="all"
SEVERITY_THRESHOLD="HIGH"
OUTPUT_FORMAT="table"
FAIL_ON_CRITICAL="true"
SKIP_DB_UPDATE="false"

# =============================================================================
# Helper Functions
# =============================================================================

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

show_usage() {
    cat << EOF
Usage: $0 [OPTIONS]

Enterprise Container Security Scanning Script

OPTIONS:
    -i, --image IMAGE_NAME          Docker image to scan (required)
    -f, --dockerfile PATH           Path to Dockerfile for analysis
    -t, --type SCAN_TYPE           Scan type: vulnerabilities, secrets, misconfig, all (default: all)
    -s, --severity LEVEL           Minimum severity level: LOW, MEDIUM, HIGH, CRITICAL (default: HIGH)
    -o, --output FORMAT            Output format: table, json, sarif (default: table)
    -r, --results-dir DIR          Directory to store scan results (default: ./security-scan-results)
    --fail-on-critical             Exit with error code if critical vulnerabilities found (default: true)
    --skip-db-update               Skip vulnerability database update (default: false)
    --no-progress                  Disable progress bar
    -h, --help                     Show this help message

EXAMPLES:
    $0 -i myapp:latest
    $0 -i myapp:latest -f ./Dockerfile -t vulnerabilities -s CRITICAL
    $0 -i myapp:latest -o json --fail-on-critical
    $0 -i myapp:latest -t secrets -o sarif

SCAN TYPES:
    vulnerabilities    Scan for known vulnerabilities (CVEs)
    secrets           Scan for exposed secrets and credentials
    misconfig         Scan for security misconfigurations
    all               Run all security scans (default)

SEVERITY LEVELS:
    CRITICAL          Critical security issues only
    HIGH              High and critical issues
    MEDIUM            Medium, high, and critical issues
    LOW               All severity levels

EOF
}

# =============================================================================
# Dependency Checks
# =============================================================================

check_dependencies() {
    log_info "Checking required dependencies..."
    
    local deps=("docker" "trivy" "hadolint")
    local missing_deps=()
    
    for dep in "${deps[@]}"; do
        if ! command -v "$dep" &> /dev/null; then
            missing_deps+=("$dep")
        fi
    done
    
    if [ ${#missing_deps[@]} -ne 0 ]; then
        log_error "Missing required dependencies: ${missing_deps[*]}"
        log_info "Please install the missing dependencies:"
        
        for dep in "${missing_deps[@]}"; do
            case $dep in
                "trivy")
                    echo "  brew install aquasecurity/trivy/trivy"
                    echo "  # or: curl -sfL https://raw.githubusercontent.com/aquasecurity/trivy/main/contrib/install.sh | sh -s -- -b /usr/local/bin"
                    ;;
                "hadolint")
                    echo "  brew install hadolint"
                    echo "  # or: docker pull hadolint/hadolint"
                    ;;
                "docker")
                    echo "  Install Docker Desktop from https://docker.com"
                    ;;
            esac
        done
        exit 1
    fi
    
    log_success "All dependencies are available"
}

# =============================================================================
# Setup Functions
# =============================================================================

setup_scan_environment() {
    log_info "Setting up scan environment..."
    
    # Create results directory
    mkdir -p "$SCAN_RESULTS_DIR"
    
    # Check if Docker is running
    if ! docker info &> /dev/null; then
        log_error "Docker is not running. Please start Docker and try again."
        exit 1
    fi
    
    # Update Trivy database unless skipped
    if [ "$SKIP_DB_UPDATE" = "false" ]; then
        log_info "Updating Trivy vulnerability database..."
        trivy image --download-db-only &> /dev/null || {
            log_warning "Failed to update Trivy database. Proceeding with existing data."
        }
    fi
    
    log_success "Scan environment ready"
}

# =============================================================================
# Scanning Functions
# =============================================================================

scan_vulnerabilities() {
    local image=$1
    local output_file="${SCAN_RESULTS_DIR}/vulnerabilities_${TIMESTAMP}.json"
    
    log_info "Scanning for vulnerabilities in $image..."
    
    local trivy_cmd="trivy image"
    trivy_cmd+=" --format json"
    trivy_cmd+=" --severity $SEVERITY_THRESHOLD,CRITICAL"
    trivy_cmd+=" --output $output_file"
    trivy_cmd+=" --no-progress"
    trivy_cmd+=" $image"
    
    if eval "$trivy_cmd"; then
        local vuln_count=$(jq '.Results[]?.Vulnerabilities // [] | length' "$output_file" 2>/dev/null | awk '{sum+=$1} END {print sum+0}')
        log_success "Vulnerability scan completed. Found $vuln_count vulnerabilities."
        
        # Generate human-readable report
        trivy image --format table --severity "$SEVERITY_THRESHOLD,CRITICAL" "$image" > "${SCAN_RESULTS_DIR}/vulnerabilities_${TIMESTAMP}.txt"
        
        return 0
    else
        log_error "Vulnerability scan failed"
        return 1
    fi
}

scan_secrets() {
    local image=$1
    local output_file="${SCAN_RESULTS_DIR}/secrets_${TIMESTAMP}.json"
    
    log_info "Scanning for secrets in $image..."
    
    # Create temporary container to scan filesystem
    local container_id
    container_id=$(docker create "$image" 2>/dev/null) || {
        log_error "Failed to create container from image $image"
        return 1
    }
    
    # Export container filesystem
    local temp_dir
    temp_dir=$(mktemp -d)
    docker export "$container_id" | tar -xC "$temp_dir" 2>/dev/null || {
        log_error "Failed to export container filesystem"
        docker rm "$container_id" &>/dev/null
        rm -rf "$temp_dir"
        return 1
    }
    
    # Scan for secrets using trivy
    if trivy fs --format json --scanners secret --output "$output_file" "$temp_dir" &>/dev/null; then
        local secrets_count=$(jq '.Results[]?.Secrets // [] | length' "$output_file" 2>/dev/null | awk '{sum+=$1} END {print sum+0}')
        log_success "Secrets scan completed. Found $secrets_count potential secrets."
        
        # Generate human-readable report
        trivy fs --format table --scanners secret "$temp_dir" > "${SCAN_RESULTS_DIR}/secrets_${TIMESTAMP}.txt" 2>/dev/null
    else
        log_warning "Secrets scan completed with warnings"
    fi
    
    # Cleanup
    docker rm "$container_id" &>/dev/null
    rm -rf "$temp_dir"
    
    return 0
}

scan_misconfigurations() {
    local image=$1
    local output_file="${SCAN_RESULTS_DIR}/misconfig_${TIMESTAMP}.json"
    
    log_info "Scanning for misconfigurations in $image..."
    
    # Scan image for misconfigurations
    if trivy image --format json --scanners misconfig --output "$output_file" "$image" &>/dev/null; then
        local misconfig_count=$(jq '.Results[]?.Misconfigurations // [] | length' "$output_file" 2>/dev/null | awk '{sum+=$1} END {print sum+0}')
        log_success "Misconfiguration scan completed. Found $misconfig_count issues."
        
        # Generate human-readable report
        trivy image --format table --scanners misconfig "$image" > "${SCAN_RESULTS_DIR}/misconfig_${TIMESTAMP}.txt" 2>/dev/null
    else
        log_warning "Misconfiguration scan completed with warnings"
    fi
    
    return 0
}

scan_dockerfile() {
    local dockerfile_path=$1
    local output_file="${SCAN_RESULTS_DIR}/dockerfile_${TIMESTAMP}.json"
    
    log_info "Scanning Dockerfile for best practices..."
    
    if [ ! -f "$dockerfile_path" ]; then
        log_warning "Dockerfile not found at $dockerfile_path, skipping Dockerfile scan"
        return 0
    fi
    
    # Scan Dockerfile with hadolint
    if hadolint --format json "$dockerfile_path" > "$output_file" 2>/dev/null; then
        local issues_count=$(jq 'length' "$output_file" 2>/dev/null || echo "0")
        log_success "Dockerfile scan completed. Found $issues_count issues."
        
        # Generate human-readable report
        hadolint --format tty "$dockerfile_path" > "${SCAN_RESULTS_DIR}/dockerfile_${TIMESTAMP}.txt" 2>/dev/null || true
    else
        log_warning "Dockerfile scan completed with warnings"
        # hadolint returns non-zero on any issues, so we capture output anyway
        hadolint --format json "$dockerfile_path" > "$output_file" 2>/dev/null || true
        hadolint --format tty "$dockerfile_path" > "${SCAN_RESULTS_DIR}/dockerfile_${TIMESTAMP}.txt" 2>/dev/null || true
    fi
    
    return 0
}

# =============================================================================
# Report Generation
# =============================================================================

generate_consolidated_report() {
    log_info "Generating consolidated security report..."
    
    local report_file="${SCAN_RESULTS_DIR}/consolidated_report_${TIMESTAMP}.json"
    local summary_file="${SCAN_RESULTS_DIR}/security_summary_${TIMESTAMP}.txt"
    
    # Initialize report structure
    cat > "$report_file" << EOF
{
    "scan_metadata": {
        "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
        "image": "$IMAGE_NAME",
        "dockerfile": "$DOCKERFILE_PATH",
        "scan_type": "$SCAN_TYPE",
        "severity_threshold": "$SEVERITY_THRESHOLD"
    },
    "results": {}
}
EOF
    
    # Merge individual scan results
    for scan_result in "${SCAN_RESULTS_DIR}"/*_"${TIMESTAMP}".json; do
        if [ -f "$scan_result" ]; then
            local scan_name
            scan_name=$(basename "$scan_result" | cut -d'_' -f1)
            jq --argjson result "$(cat "$scan_result")" ".results.$scan_name = \$result" "$report_file" > "${report_file}.tmp" && mv "${report_file}.tmp" "$report_file"
        fi
    done
    
    # Generate summary
    cat > "$summary_file" << EOF
=============================================================================
Enterprise Container Security Scan Summary
=============================================================================
Scan Date: $(date)
Image: $IMAGE_NAME
Dockerfile: $DOCKERFILE_PATH
Scan Type: $SCAN_TYPE
Severity Threshold: $SEVERITY_THRESHOLD

EOF
    
    # Add scan results summary
    if [ -f "${SCAN_RESULTS_DIR}/vulnerabilities_${TIMESTAMP}.json" ]; then
        local vuln_count
        vuln_count=$(jq '.Results[]?.Vulnerabilities // [] | length' "${SCAN_RESULTS_DIR}/vulnerabilities_${TIMESTAMP}.json" 2>/dev/null | awk '{sum+=$1} END {print sum+0}')
        echo "Vulnerabilities Found: $vuln_count" >> "$summary_file"
    fi
    
    if [ -f "${SCAN_RESULTS_DIR}/secrets_${TIMESTAMP}.json" ]; then
        local secrets_count
        secrets_count=$(jq '.Results[]?.Secrets // [] | length' "${SCAN_RESULTS_DIR}/secrets_${TIMESTAMP}.json" 2>/dev/null | awk '{sum+=$1} END {print sum+0}')
        echo "Secrets Found: $secrets_count" >> "$summary_file"
    fi
    
    if [ -f "${SCAN_RESULTS_DIR}/misconfig_${TIMESTAMP}.json" ]; then
        local misconfig_count
        misconfig_count=$(jq '.Results[]?.Misconfigurations // [] | length' "${SCAN_RESULTS_DIR}/misconfig_${TIMESTAMP}.json" 2>/dev/null | awk '{sum+=$1} END {print sum+0}')
        echo "Misconfigurations Found: $misconfig_count" >> "$summary_file"
    fi
    
    if [ -f "${SCAN_RESULTS_DIR}/dockerfile_${TIMESTAMP}.json" ]; then
        local dockerfile_issues
        dockerfile_issues=$(jq 'length' "${SCAN_RESULTS_DIR}/dockerfile_${TIMESTAMP}.json" 2>/dev/null || echo "0")
        echo "Dockerfile Issues Found: $dockerfile_issues" >> "$summary_file"
    fi
    
    echo "" >> "$summary_file"
    echo "Detailed reports available in: $SCAN_RESULTS_DIR" >> "$summary_file"
    echo "Consolidated report: $report_file" >> "$summary_file"
    
    log_success "Consolidated report generated: $report_file"
    log_success "Summary report generated: $summary_file"
    
    # Display summary
    cat "$summary_file"
}

check_critical_vulnerabilities() {
    local vuln_file="${SCAN_RESULTS_DIR}/vulnerabilities_${TIMESTAMP}.json"
    
    if [ ! -f "$vuln_file" ]; then
        return 0
    fi
    
    local critical_count
    critical_count=$(jq '.Results[]?.Vulnerabilities // [] | map(select(.Severity == "CRITICAL")) | length' "$vuln_file" 2>/dev/null | awk '{sum+=$1} END {print sum+0}')
    
    if [ "$critical_count" -gt 0 ] && [ "$FAIL_ON_CRITICAL" = "true" ]; then
        log_error "Found $critical_count critical vulnerabilities. Failing due to --fail-on-critical flag."
        return 1
    fi
    
    return 0
}

# =============================================================================
# Main Execution
# =============================================================================

main() {
    # Parse command line arguments
    while [[ $# -gt 0 ]]; do
        case $1 in
            -i|--image)
                IMAGE_NAME="$2"
                shift 2
                ;;
            -f|--dockerfile)
                DOCKERFILE_PATH="$2"
                shift 2
                ;;
            -t|--type)
                SCAN_TYPE="$2"
                shift 2
                ;;
            -s|--severity)
                SEVERITY_THRESHOLD="$2"
                shift 2
                ;;
            -o|--output)
                OUTPUT_FORMAT="$2"
                shift 2
                ;;
            -r|--results-dir)
                SCAN_RESULTS_DIR="$2"
                shift 2
                ;;
            --fail-on-critical)
                FAIL_ON_CRITICAL="true"
                shift
                ;;
            --skip-db-update)
                SKIP_DB_UPDATE="true"
                shift
                ;;
            --no-progress)
                # Already handled in trivy commands
                shift
                ;;
            -h|--help)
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
    
    # Validate required parameters
    if [ -z "$IMAGE_NAME" ]; then
        log_error "Image name is required. Use -i or --image option."
        show_usage
        exit 1
    fi
    
    # Validate scan type
    case $SCAN_TYPE in
        vulnerabilities|secrets|misconfig|all)
            ;;
        *)
            log_error "Invalid scan type: $SCAN_TYPE"
            show_usage
            exit 1
            ;;
    esac
    
    # Validate severity threshold
    case $SEVERITY_THRESHOLD in
        LOW|MEDIUM|HIGH|CRITICAL)
            ;;
        *)
            log_error "Invalid severity threshold: $SEVERITY_THRESHOLD"
            show_usage
            exit 1
            ;;
    esac
    
    log_info "Starting enterprise container security scan..."
    log_info "Image: $IMAGE_NAME"
    log_info "Scan type: $SCAN_TYPE"
    log_info "Severity threshold: $SEVERITY_THRESHOLD"
    
    # Check dependencies
    check_dependencies
    
    # Setup environment
    setup_scan_environment
    
    # Verify image exists
    if ! docker image inspect "$IMAGE_NAME" &>/dev/null; then
        log_error "Image $IMAGE_NAME not found locally. Please pull or build the image first."
        exit 1
    fi
    
    # Execute scans based on scan type
    local scan_exit_code=0
    
    case $SCAN_TYPE in
        vulnerabilities)
            scan_vulnerabilities "$IMAGE_NAME" || scan_exit_code=$?
            ;;
        secrets)
            scan_secrets "$IMAGE_NAME" || scan_exit_code=$?
            ;;
        misconfig)
            scan_misconfigurations "$IMAGE_NAME" || scan_exit_code=$?
            ;;
        all)
            scan_vulnerabilities "$IMAGE_NAME" || scan_exit_code=$?
            scan_secrets "$IMAGE_NAME" || scan_exit_code=$?
            scan_misconfigurations "$IMAGE_NAME" || scan_exit_code=$?
            
            if [ -n "$DOCKERFILE_PATH" ]; then
                scan_dockerfile "$DOCKERFILE_PATH" || scan_exit_code=$?
            fi
            ;;
    esac
    
    # Generate consolidated report
    generate_consolidated_report
    
    # Check for critical vulnerabilities
    if ! check_critical_vulnerabilities; then
        exit 1
    fi
    
    if [ $scan_exit_code -eq 0 ]; then
        log_success "Security scan completed successfully!"
    else
        log_warning "Security scan completed with some issues. Check the reports for details."
    fi
    
    exit $scan_exit_code
}

# Execute main function with all arguments
main "$@"
